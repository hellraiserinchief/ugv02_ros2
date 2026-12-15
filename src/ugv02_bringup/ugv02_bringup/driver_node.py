"""ugv02_driver: ROS 2 bridge to the Waveshare UGV02 ESP32 sub-controller.

Subscribes /cmd_vel and publishes /odom/wheel, /imu/data_raw, /imu/mag,
/battery_voltage. Does NOT broadcast TF: the EKF owns odom -> base_footprint.
"""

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

        if self.cmd_mode not in ('ros', 'wheel'):
            raise ValueError("cmd_mode must be 'ros' or 'wheel'")

        self.odom = protocol.DiffDriveOdometry(self.track_width)
        self.ser = None
        self.write_lock = threading.Lock()
        self.last_cmd_time = None
        self.stopped = True
        self.running = True
        self.bad_lines = 0
        self.last_feedback = None
        self.feedback_stale = False

        self.odom_pub = self.create_publisher(Odometry, 'odom/wheel', 10)
        # Reliable publishers match both reliable and best-effort subscribers.
        self.imu_pub = self.create_publisher(Imu, 'imu/data_raw', 10)
        self.mag_pub = self.create_publisher(MagneticField, 'imu/mag', 10)
        self.volt_pub = self.create_publisher(Float32, 'battery_voltage', 10)
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd_vel, 10)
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
        if self.stopped or self.last_cmd_time is None:
            return
        if time.monotonic() - self.last_cmd_time > self.cmd_timeout:
            if self.send_velocity(0.0, 0.0):
                self.stopped = True
                self.get_logger().info('cmd_vel timeout: stopping base')

    def shutdown(self):
        self.running = False
        self.send_velocity(0.0, 0.0)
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
