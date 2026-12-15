"""ugv02_power: publishes the TX2 supply measured by an INA219 on the TX2's I2C.

Publishes sensor_msgs/BatteryState on /tx2/battery. If the INA219 is not
present (not wired yet, wrong bus/address) it warns and keeps retrying.
"""

import math

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import BatteryState

from ugv02_bringup.ina219 import Ina219


class Ugv02Power(Node):

    def __init__(self):
        super().__init__('ugv02_power')
        p = self.declare_parameter
        self.i2c_bus = p('i2c_bus', 1).value
        self.address = p('address', 0x40).value
        self.shunt_ohms = p('shunt_ohms', 0.1).value
        self.rate = max(0.1, float(p('rate', 2.0).value))
        self.low_voltage_warn = p('low_voltage_warn', 12.0).value
        self.frame_id = p('frame_id', 'base_link').value

        self.sensor = None
        self.pub = self.create_publisher(BatteryState, 'tx2/battery', 10)
        self.create_timer(1.0 / self.rate, self.tick)
        self.get_logger().info('ugv02_power: /dev/i2c-%d addr 0x%02x shunt %.3f ohm'
                               % (self.i2c_bus, self.address, self.shunt_ohms))

    def tick(self):
        if self.sensor is None:
            try:
                self.sensor = Ina219(self.i2c_bus, self.address, self.shunt_ohms).open()
                self.get_logger().info('INA219 found')
            except (OSError, IOError) as e:
                self.sensor = None
                self.get_logger().warn(
                    'INA219 not available on /dev/i2c-%d @0x%02x: %s'
                    % (self.i2c_bus, self.address, e), throttle_duration_sec=30.0)
                return
        try:
            r = self.sensor.read()
        except (OSError, IOError) as e:
            self.get_logger().warn('INA219 read failed: %s' % e, throttle_duration_sec=10.0)
            self.sensor.close()
            self.sensor = None
            return

        msg = BatteryState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        msg.voltage = float(r['voltage'])
        # INA219 reads positive for VIN+ -> VIN- (load drawing). BatteryState
        # convention: negative current = discharging.
        msg.current = -float(r['current'])
        msg.charge = msg.capacity = msg.design_capacity = math.nan
        msg.percentage = math.nan
        msg.temperature = math.nan
        msg.present = True
        msg.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        msg.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_LIFE
        if r['overflow']:
            msg.power_supply_health = BatteryState.POWER_SUPPLY_HEALTH_UNKNOWN
            self.get_logger().warn('INA219 math overflow (current beyond shunt range)',
                                   throttle_duration_sec=10.0)
        else:
            msg.power_supply_health = BatteryState.POWER_SUPPLY_HEALTH_GOOD
        self.pub.publish(msg)

        if r['voltage'] < self.low_voltage_warn:
            self.get_logger().warn('TX2 supply low: %.2f V' % r['voltage'],
                                   throttle_duration_sec=30.0)

    def destroy_node(self):
        if self.sensor is not None:
            self.sensor.close()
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
