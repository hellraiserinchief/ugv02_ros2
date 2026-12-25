"""ugv02_power: TX2 power and thermal monitoring.

Sources:
  * the TX2's built-in INA3221 rail monitors (VDD_IN, VDD_SYS_CPU, VDD_SYS_GPU, ...)
    and thermal zones, read from sysfs (needs root: the privileged container);
  * optionally an external INA219 on the TX2's I2C bus, between the battery and
    the TX2. If it is not found at startup it is skipped (logged once).

Publishes:
  /tx2/battery    sensor_msgs/BatteryState  TX2 supply: external INA219 if present,
                                            else the built-in VDD_IN rail (module
                                            input: supply voltage, module current)
  /tx2/power_in   std_msgs/Float32          TX2 module input power (W, VDD_IN)
  /tx2/temperature sensor_msgs/Temperature  hottest thermal zone not in thermal_ignore
                                            (drives ugv02_fan)
  /diagnostics    diagnostic_msgs/DiagnosticArray  every rail, every thermal zone

Clean shutdown: if the smoothed supply voltage stays below shutdown_voltage
for shutdown_delay seconds, it writes shutdown_file (in /run/ugv02, shared with
the host) and keeps it fresh; the host's ugv02-oled service counts down and
powers the TX2 off. If the voltage recovers, the file is removed (host cancels).
"""

import math
import time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from sensor_msgs.msg import BatteryState, Temperature
from std_msgs.msg import Float32

from ugv02_bringup import tegra_power
from ugv02_bringup.ina219 import Ina219
from ugv02_bringup.low_battery import LowBattery, remove_request, write_request

# DiagnosticStatus.level is a `byte` field: rclpy wants bytes, not int.
OK, WARN, ERROR = DiagnosticStatus.OK, DiagnosticStatus.WARN, DiagnosticStatus.ERROR
LEVELS = (OK, WARN, ERROR)


def _kv(key, value):
    return KeyValue(key=key, value=value)


class Ugv02Power(Node):

    def __init__(self):
        super().__init__('ugv02_power')
        p = self.declare_parameter
        self.use_ina219 = p('ina219', True).value
        self.i2c_bus = p('i2c_bus', 1).value
        self.address = p('address', 0x40).value
        self.shunt_ohms = p('shunt_ohms', 0.1).value
        self.rate = max(0.1, float(p('rate', 1.0).value))
        self.low_voltage_warn = p('low_voltage_warn', 12.0).value
        self.temp_warn = p('temp_warn', 80.0).value
        self.temp_error = p('temp_error', 90.0).value
        self.thermal_ignore = list(p('thermal_ignore', ['PMIC-Die', 'thermal-fan-est']).value)
        self.frame_id = p('frame_id', 'base_link').value
        self.shutdown_file = p('shutdown_file', '/run/ugv02/shutdown.json').value
        self.low = LowBattery(shutdown_v=float(p('shutdown_voltage', 12.0).value),
                              delay_s=float(p('shutdown_delay', 30.0).value))
        self.request_warned = False
        self.last_source = None
        remove_request(self.shutdown_file)   # a leftover from an earlier run is not ours
        if self.low.enabled:
            self.get_logger().info('clean shutdown below %.2f V for %.0f s (%s)'
                                   % (self.low.shutdown_v, self.low.delay_s, self.shutdown_file))

        self.ina = None
        if self.use_ina219:
            self.ina = self._open_ina219()

        self.rails = tegra_power.discover_rails()
        if self.rails:
            self.get_logger().info('TX2 rails: %s' % ', '.join(r.name for r in self.rails))
        else:
            self.get_logger().warn(
                'no TX2 INA3221 rails readable under %s (run as root / privileged container)'
                % tegra_power.INA3221_ROOT)

        self.battery_pub = self.create_publisher(BatteryState, 'tx2/battery', 10)
        self.power_pub = self.create_publisher(Float32, 'tx2/power_in', 10)
        self.temp_pub = self.create_publisher(Temperature, 'tx2/temperature', 10)
        self.diag_pub = self.create_publisher(DiagnosticArray, 'diagnostics', 10)
        self.create_timer(1.0 / self.rate, self.tick)
        self.create_timer(1.0, self._write_request)   # the host needs it fresh, whatever `rate` is

    # ----------------------------------------------------------------- INA219
    def _open_ina219(self):
        sensor = Ina219(self.i2c_bus, self.address, self.shunt_ohms)
        try:
            sensor.open()
            sensor.read()   # a write can succeed on a busy bus; make sure reads work too
        except (OSError, IOError) as e:
            sensor.close()
            self.get_logger().info(
                'external INA219 not found on /dev/i2c-%d @0x%02x (%s): skipping it'
                % (self.i2c_bus, self.address, e))
            return None
        self.get_logger().info('external INA219 found on /dev/i2c-%d @0x%02x'
                               % (self.i2c_bus, self.address))
        return sensor

    def _read_ina219(self):
        if self.ina is None:
            return None
        try:
            return self.ina.read()
        except (OSError, IOError) as e:
            self.get_logger().warn('external INA219 read failed: %s' % e,
                                   throttle_duration_sec=10.0)
            return None

    # ------------------------------------------------------------------- tick
    def tick(self):
        stamp = self.get_clock().now().to_msg()
        rails = tegra_power.read_rails(self.rails)
        thermal = tegra_power.read_thermal()
        ina = self._read_ina219()

        by_name = dict((name, (v, a, w)) for name, v, a, w in rails)
        if tegra_power.INPUT_RAIL in by_name:
            self.power_pub.publish(Float32(data=float(by_name[tegra_power.INPUT_RAIL][2])))

        # Supply: external INA219 if fitted (whole TX2 board), else VDD_IN
        # (correct supply voltage; current covers the module only).
        supply = None
        if ina is not None:
            supply = (ina['voltage'], ina['current'], 'external INA219', ina['overflow'])
        elif tegra_power.INPUT_RAIL in by_name:
            v, a, _w = by_name[tegra_power.INPUT_RAIL]
            supply = (v, a, tegra_power.INPUT_RAIL, False)
        if supply is not None:
            self.battery_pub.publish(self._battery_msg(stamp, supply))
            self._check_low_battery(supply)

        diag = DiagnosticArray()
        diag.header.stamp = stamp
        diag.status.append(self._power_status(rails, supply))
        hottest = tegra_power.thermal_level(
            thermal, self.temp_warn, self.temp_error, self.thermal_ignore)
        if hottest[1] is not None:
            temp = Temperature()
            temp.header.stamp = stamp
            temp.header.frame_id = self.frame_id
            temp.temperature = float(hottest[2])
            temp.variance = 0.0   # unknown
            self.temp_pub.publish(temp)
        diag.status.append(self._thermal_status(thermal, hottest))
        self.diag_pub.publish(diag)

    def _check_low_battery(self, supply):
        volts, _amps, source, _overflow = supply
        action = self.low.update(volts, time.monotonic())
        if action == 'request':
            self.get_logger().error(
                'TX2 battery %.2f V below %.2f V for %.0f s: requesting a clean shutdown'
                % (self.low.volts, self.low.shutdown_v, self.low.delay_s))
        elif action == 'cancel':
            remove_request(self.shutdown_file)
            self.get_logger().warn('TX2 battery recovered (%.2f V): shutdown request withdrawn'
                                   % self.low.volts)
        self.last_source = source
        self._write_request()

    def _write_request(self):
        if self.low.requested:
            # Rewritten every second: the host acts only on a fresh file.
            try:
                write_request(self.shutdown_file, {
                    'reason': 'low battery', 'voltage': round(self.low.volts, 2),
                    'threshold': self.low.shutdown_v, 'source': self.last_source})
                self.request_warned = False
            except (OSError, IOError) as e:
                if not self.request_warned:
                    self.get_logger().error('cannot write %s (%s): no clean shutdown! '
                                            'is /run/ugv02 mounted?' % (self.shutdown_file, e))
                    self.request_warned = True

    def _battery_msg(self, stamp, supply):
        volts, amps, source, overflow = supply
        msg = BatteryState()
        msg.header.stamp = stamp
        msg.header.frame_id = self.frame_id
        msg.voltage = float(volts)
        # Sensors read positive while the TX2 draws power; BatteryState uses
        # negative current for discharging.
        msg.current = -float(amps)
        msg.charge = msg.capacity = msg.design_capacity = math.nan
        msg.percentage = math.nan
        msg.temperature = math.nan
        msg.present = True
        msg.location = source
        msg.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        msg.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_UNKNOWN
        msg.power_supply_health = (BatteryState.POWER_SUPPLY_HEALTH_UNKNOWN if overflow
                                   else BatteryState.POWER_SUPPLY_HEALTH_GOOD)
        return msg

    def _power_status(self, rails, supply):
        st = DiagnosticStatus(name='ugv02_power: TX2 power', hardware_id='tx2')
        if not rails and supply is None:
            st.level, st.message = WARN, 'no power data (rails unreadable, no INA219)'
            return st
        st.level, st.message = OK, 'OK'
        if supply is not None:
            volts, amps, source, overflow = supply
            st.values.append(_kv('supply source', source))
            st.values.append(_kv('supply voltage (V)', '%.2f' % volts))
            st.values.append(_kv('supply current (A)', '%.3f' % amps))
            if volts < self.low_voltage_warn:
                st.level = WARN
                st.message = 'supply low: %.2f V (< %.1f V)' % (volts, self.low_voltage_warn)
                self.get_logger().warn('TX2 supply low: %.2f V' % volts,
                                       throttle_duration_sec=30.0)
            elif overflow:
                st.level, st.message = WARN, 'external INA219 overflow (beyond shunt range)'
            if self.low.requested:
                st.level = ERROR
                st.message = 'battery %.2f V: clean shutdown requested' % self.low.volts
        for name, v, a, w in rails:
            st.values.append(_kv(name, '%.2f V  %.3f A  %.2f W' % (v, a, w)))
        return st

    def _thermal_status(self, thermal, hottest):
        st = DiagnosticStatus(name='ugv02_power: TX2 thermal', hardware_id='tx2')
        level, hot_name, hot_c = hottest
        st.level = LEVELS[level]
        if not thermal:
            st.message = 'no thermal zones readable'
            st.level = WARN
        elif hot_name is None:
            st.message = 'all thermal zones ignored'
        else:
            st.message = 'hottest %s %.1f C' % (hot_name, hot_c)
            if level != 0:
                self.get_logger().warn('TX2 hot: %s' % st.message, throttle_duration_sec=30.0)
        for name, temp in thermal:
            st.values.append(_kv(name + ' (C)', '%.1f' % temp))
        return st

    def destroy_node(self):
        # The host must not power off on a request nobody renews any more (e.g. the
        # container was stopped mid-countdown: the fan would be left at its fail-safe).
        remove_request(self.shutdown_file)
        if self.ina is not None:
            self.ina.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = Ugv02Power()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
