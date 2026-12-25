"""ugv02_driver: ROS 2 bridge to the Waveshare UGV02 ESP32 sub-controller.

Subscribes /cmd_vel and publishes /odom/wheel, /imu/data_raw, /imu/mag,
/battery_voltage. Does NOT broadcast TF: the EKF owns odom -> base_footprint.

Also subscribes /fan/duty (0..1, from ugv02_fan) and sets the fan's switched
output (fan_channel: IO4 or IO5) with {"T":132}. The command is repeated every
fan_refresh seconds, so a reset ESP32 (which boots with the output off) gets it
back. No /fan/duty for fan_timeout (or none at all within fan_start_grace of
startup), and this node exiting, set fan_failsafe_duty: the TX2 keeps heating
after the container stops. Exiting because the TX2 is powering off (the host
wrote poweroff_marker) turns the fan off instead: it runs from the rover pack
and would otherwise drain it with nothing left to cool. fan_channel '' leaves
both outputs alone.
"""

import os
import threading
import time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu, MagneticField
from std_msgs.msg import Float32

import serial

from ugv02_bringup import protocol


def _diag6(values):
    cov = [0.0] * 36
    for i, v in enumerate(values):
        cov[i * 7] = v
    return cov


def _diag3(values):
    cov = [0.0] * 9
    for i, v in enumerate(values):
        cov[i * 4] = v
    return cov


class Ugv02Driver(Node):

    def __init__(self):
        super().__init__('ugv02_driver')
        p = self.declare_parameter
        self.port = p('port', '/dev/ugv_esp32').value
        self.baud = p('baud', 115200).value
        self.cmd_mode = p('cmd_mode', 'ros').value          # 'ros' (T:13) or 'wheel' (T:1)
        self.track_width = p('track_width', 0.20).value
        self.max_linear = p('max_linear', 0.4).value
        self.max_angular = p('max_angular', 2.0).value
        self.cmd_timeout = p('cmd_timeout', 1.0).value
        self.feedback_interval_ms = p('feedback_interval_ms', 50).value
        self.odom_frame = p('odom_frame', 'odom').value
        self.base_frame = p('base_frame', 'base_footprint').value
        self.imu_frame = p('imu_frame', 'imu_link').value
        self.reconnect_period = p('reconnect_period', 1.0).value
        self.feedback_timeout = p('feedback_timeout', 1.0).value
        self.fan_channel = p('fan_channel', 'IO4').value      # IO4, IO5, or '' = no fan
        self.fan_timeout = p('fan_timeout', 5.0).value
        self.fan_failsafe_duty = p('fan_failsafe_duty', 1.0).value
        self.fan_start_grace = p('fan_start_grace', 15.0).value
        self.fan_refresh = p('fan_refresh', 2.0).value
        self.fan_kick_s = p('fan_kick_s', 2.0).value
        self.poweroff_marker = p('poweroff_marker', '/run/ugv02/poweroff').value

        if self.cmd_mode not in ('ros', 'wheel'):
            raise ValueError("cmd_mode must be 'ros' or 'wheel'")
        if self.fan_channel not in ('IO4', 'IO5', ''):
            raise ValueError("fan_channel must be 'IO4', 'IO5' or ''")
        if self.duty_level(self.fan_failsafe_duty) is None:
            raise ValueError('fan_failsafe_duty must be a number in 0..1')

        self.odom = protocol.DiffDriveOdometry(self.track_width)
        self.ser = None
        self.write_lock = threading.Lock()
        self.last_cmd_time = None
        self.stopped = True
        self.running = True
        self.bad_lines = 0
        self.last_feedback = None
        self.feedback_stale = False
        # Both T:132 outputs are sent together; the one that is not the fan stays 0.
        self.io = {'IO4': 0, 'IO5': 0}
        self.io_sent = None          # what the ESP32 last got
        self.io_sent_at = None       # when (monotonic)
        self.startups = 0            # bumped by send_startup() (reader thread)
        self.startups_sent = 0       # value of startups when T:132 was last written
        self.fan_kick_until = None   # full duty after a (re)connect: the fan was stopped
        self.start_time = time.monotonic()
        self.last_fan_time = None    # None until the first /fan/duty
        self.fan_failsafe = False

        self.odom_pub = self.create_publisher(Odometry, 'odom/wheel', 10)
        # Reliable publishers match both reliable and best-effort subscribers.
        self.imu_pub = self.create_publisher(Imu, 'imu/data_raw', 10)
        self.mag_pub = self.create_publisher(MagneticField, 'imu/mag', 10)
        self.volt_pub = self.create_publisher(Float32, 'battery_voltage', 10)
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd_vel, 10)
        if self.fan_channel:
            self.create_subscription(Float32, 'fan/duty', self.on_fan_duty, 10)
        self.create_timer(0.05, self.watchdog)

        self.reader = threading.Thread(target=self.read_loop, daemon=True)
        self.reader.start()
        self.get_logger().info(
            'ugv02_driver: port=%s baud=%d cmd_mode=%s track_width=%.3f'
            % (self.port, self.baud, self.cmd_mode, self.track_width))

    # ---------------------------------------------------------------- serial
    def open_port(self):
        try:
            ser = serial.Serial(self.port, self.baud, timeout=0.1, write_timeout=0.2)
        except (serial.SerialException, OSError) as e:
            self.get_logger().warn('cannot open %s: %s' % (self.port, e),
                                   throttle_duration_sec=10.0)
            return False
        try:
            ser.reset_input_buffer()
        except (serial.SerialException, OSError):
            pass
        with self.write_lock:
            self.ser = ser
        self.last_feedback = time.monotonic()
        self.send_startup()
        self.get_logger().info('connected to %s' % self.port)
        return True

    def send_startup(self):
        for cmd in protocol.startup_commands(self.feedback_interval_ms):
            self.write(cmd)
        # New connection or rebooted ESP32: its outputs are off. The fan watchdog
        # sees the new count and resends the duty, kick-started.
        self.fan_kick_until = time.monotonic() + self.fan_kick_s
        self.startups += 1

    def close_port(self):
        with self.write_lock:
            ser, self.ser = self.ser, None
        if ser is not None:
            try:
                ser.close()
            except Exception:
                pass

    def write(self, data):
        with self.write_lock:
            if self.ser is None:
                return False
            try:
                self.ser.write(data)
                return True
            except (serial.SerialException, OSError) as e:
                self.get_logger().warn('serial write failed: %s' % e,
                                       throttle_duration_sec=5.0)
                return False

    def read_loop(self):
        while self.running and rclpy.ok():
            try:
                self.read_once()
            except Exception as e:  # keep the reader alive on anything unexpected
                if not self.running:
                    break
                self.get_logger().error('reader error: %r' % (e,), throttle_duration_sec=5.0)
                time.sleep(0.1)

    def read_once(self):
        ser = self.ser
        if ser is None:
            if not self.open_port():
                time.sleep(self.reconnect_period)
            return
        try:
            line = ser.readline()
        except (serial.SerialException, OSError, TypeError, AttributeError) as e:
            if not self.running:
                return
            self.get_logger().error('serial read failed, reconnecting: %s' % e)
            self.close_port()
            time.sleep(self.reconnect_period)
            return
        if line.strip():
            fb = protocol.parse_feedback(line)
            if fb is None:
                self.bad_lines += 1
                # Throttled sample so "ESP32 talking but every line rejected"
                # is distinguishable from "ESP32 silent".
                self.get_logger().warn(
                    'unparsed ESP32 line (%d so far): %r' % (self.bad_lines, line[:200]),
                    throttle_duration_sec=10.0)
            else:
                self.last_feedback = time.monotonic()
                if self.feedback_stale:
                    self.feedback_stale = False
                    self.get_logger().info('ESP32 feedback resumed')
                self.publish_feedback(fb)
        if (self.last_feedback is not None
                and time.monotonic() - self.last_feedback > self.feedback_timeout):
            # ESP32 rebooted or stopped streaming: re-enable feedback.
            if not self.feedback_stale:
                self.get_logger().warn('no ESP32 feedback for %.1f s, resending startup commands'
                                       % self.feedback_timeout)
            self.feedback_stale = True
            self.send_startup()
            self.last_feedback = time.monotonic()

    # ------------------------------------------------------------- publishing
    def publish_feedback(self, fb):
        stamp = self.get_clock().now()
        stamp_msg = stamp.to_msg()

        imu = Imu()
        imu.header.stamp = stamp_msg
        imu.header.frame_id = self.imu_frame
        imu.orientation_covariance[0] = -1.0   # orientation not provided
        imu.angular_velocity.x, imu.angular_velocity.y, imu.angular_velocity.z = fb.gyro
        imu.angular_velocity_covariance = _diag3([4e-4] * 3)
        (imu.linear_acceleration.x, imu.linear_acceleration.y,
         imu.linear_acceleration.z) = fb.accel
        imu.linear_acceleration_covariance = _diag3([4e-2] * 3)
        self.imu_pub.publish(imu)

        if fb.mag is not None:
            mag = MagneticField()
            mag.header = imu.header
            # sensor_msgs/MagneticField is in Tesla.
            mag.magnetic_field.x = fb.mag[0] * 1e-6
            mag.magnetic_field.y = fb.mag[1] * 1e-6
            mag.magnetic_field.z = fb.mag[2] * 1e-6
            self.mag_pub.publish(mag)

        if fb.voltage is not None:
            self.volt_pub.publish(Float32(data=float(fb.voltage)))

        # Monotonic time: immune to wall-clock steps (NTP) on the TX2.
        self.odom.update(fb.odom_left, fb.odom_right, time.monotonic())
        od = Odometry()
        od.header.stamp = stamp_msg
        od.header.frame_id = self.odom_frame
        od.child_frame_id = self.base_frame
        od.pose.pose.position.x = self.odom.x
        od.pose.pose.position.y = self.odom.y
        q = protocol.yaw_to_quaternion(self.odom.yaw)
        (od.pose.pose.orientation.x, od.pose.pose.orientation.y,
         od.pose.pose.orientation.z, od.pose.pose.orientation.w) = q
        od.pose.covariance = _diag6([0.01, 0.01, 1e6, 1e6, 1e6, 0.05])
        od.twist.twist.linear.x = self.odom.v
        od.twist.twist.angular.z = self.odom.w
        # Odometer counts are 1 cm; velocity is coarse even after windowing.
        od.twist.covariance = _diag6([0.05, 0.05, 1e6, 1e6, 1e6, 0.5])
        self.odom_pub.publish(od)

    # ---------------------------------------------------------------- command
    def send_velocity(self, linear, angular):
        if self.cmd_mode == 'ros':
            data = protocol.encode_ros_ctrl(linear, angular)
        else:
            left, right = protocol.scale_to_limit(
                protocol.twist_to_wheels(linear, angular, self.track_width), self.max_linear)
            data = protocol.encode_wheel_speeds(left, right)
        return self.write(data)

    def on_cmd_vel(self, msg):
        linear = protocol.clamp(msg.linear.x, self.max_linear)
        angular = protocol.clamp(msg.angular.z, self.max_angular)
        self.last_cmd_time = time.monotonic()
        sent = self.send_velocity(linear, angular)
        # Only consider the base stopped if the zero command actually went out;
        # otherwise the watchdog keeps retrying the stop.
        self.stopped = (linear == 0.0 and angular == 0.0) and sent

    def watchdog(self):
        self.fan_watchdog()
        if self.stopped or self.last_cmd_time is None:
            return
        if time.monotonic() - self.last_cmd_time > self.cmd_timeout:
            if self.send_velocity(0.0, 0.0):
                self.stopped = True
                self.get_logger().info('cmd_vel timeout: stopping base')

    # -------------------------------------------------------------------- fan
    @staticmethod
    def duty_level(duty):
        """0..1 -> 0..255; None/NaN -> None."""
        try:
            duty = float(duty)
        except (TypeError, ValueError):
            return None
        if duty != duty:   # NaN
            return None
        return int(round(max(0.0, min(1.0, duty)) * 255))

    def on_fan_duty(self, msg):
        level = self.duty_level(msg.data)
        if level is None:
            level = self.duty_level(self.fan_failsafe_duty)
        self.last_fan_time = time.monotonic()
        if self.fan_failsafe:
            self.fan_failsafe = False
            self.get_logger().info('/fan/duty resumed')
        self.io[self.fan_channel] = level

    def fan_watchdog(self):
        if not self.fan_channel:
            return
        now = time.monotonic()
        if self.last_fan_time is None:
            if now - self.start_time < self.fan_start_grace:
                return   # give ugv02_fan time to start; leave the output as it is
            silent, limit = True, self.fan_start_grace
        else:
            silent, limit = now - self.last_fan_time > self.fan_timeout, self.fan_timeout
        if silent and not self.fan_failsafe:
            self.fan_failsafe = True
            self.io[self.fan_channel] = self.duty_level(self.fan_failsafe_duty)
            self.get_logger().warn('no /fan/duty for %.1f s (is ugv02_fan running?): '
                                   'fan at fail-safe %d%%'
                                   % (limit, round(self.fan_failsafe_duty * 100)))
        # Read the reconnect count first: send_startup() sets fan_kick_until before
        # bumping it, so a new count always comes with its kick deadline.
        startups = self.startups
        io = dict(self.io)
        if (self.fan_kick_until is not None and now < self.fan_kick_until
                and io[self.fan_channel] > 0):
            io[self.fan_channel] = 255
        due = (io != self.io_sent or startups != self.startups_sent
               or self.io_sent_at is None or now - self.io_sent_at > self.fan_refresh)
        if due and self.ser is not None:
            if self.write(protocol.encode_io_pwm(io['IO4'], io['IO5'])):
                self.io_sent, self.io_sent_at, self.startups_sent = io, now, startups

    def shutdown(self):
        self.running = False
        self.send_velocity(0.0, 0.0)
        if self.fan_channel:
            powering_off = bool(self.poweroff_marker) and os.path.exists(self.poweroff_marker)
            duty = 0.0 if powering_off else self.fan_failsafe_duty
            self.io[self.fan_channel] = self.duty_level(duty)
            self.write(protocol.encode_io_pwm(self.io['IO4'], self.io['IO5']))
        try:
            self.reader.join(timeout=1.0)
        except KeyboardInterrupt:
            pass  # second Ctrl-C (terminal + launch both send SIGINT); stop already sent
        self.close_port()


def main(args=None):
    rclpy.init(args=args)
    node = Ugv02Driver()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
