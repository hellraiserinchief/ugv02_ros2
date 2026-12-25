"""ugv02_status: gathers robot status in ROS for the TX2 OLED.

Subscribes to the rover battery, the TX2 battery, /scan, /odom/wheel,
/audio/vad, /fan/duty and /rosout, and once a second writes a small JSON file into
status_dir. The host service ugv02-oled (outside the container) reads that
file and draws it. This node never touches the display itself, so the
display keeps working when ROS is down.
"""
import time

import rclpy
from nav_msgs.msg import Odometry
from rcl_interfaces.msg import Log
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState, LaserScan
from std_msgs.msg import Bool, Float32

from .status import StatusTracker, write_atomic


class StatusNode(Node):

    def __init__(self):
        super().__init__('ugv02_status')
        self.path = self.declare_parameter('status_file', '/run/ugv02/status.json').value
        rate = float(self.declare_parameter('rate', 1.0).value)
        if rate <= 0:
            raise ValueError('rate must be > 0')
        self.tracker = StatusTracker()
        self.warned = False

        sensor = qos_profile_sensor_data
        self.create_subscription(Float32, '/battery_voltage', self.on_battery, sensor)
        self.create_subscription(BatteryState, '/tx2/battery', self.on_tx2, sensor)
        self.create_subscription(LaserScan, '/scan', lambda m: self.tracker.scan.tick(time.time()), sensor)
        self.create_subscription(Odometry, '/odom/wheel', lambda m: self.tracker.odom.tick(time.time()), sensor)
        self.create_subscription(Bool, '/audio/vad', lambda m: self.tracker.vad.tick(time.time()), sensor)
        self.create_subscription(Float32, '/fan/duty', lambda m: self.tracker.on_fan(m.data, time.time()), sensor)
        self.create_subscription(Log, '/rosout', self.on_log, 100)
        self.create_timer(1.0 / rate, self.tick)
        self.get_logger().info('writing robot status to %s' % self.path)

    def on_battery(self, msg):
        self.tracker.on_battery(msg.data, time.time())

    def on_tx2(self, msg):
        self.tracker.on_tx2(msg.voltage, msg.current, msg.location, time.time())

    def on_log(self, msg):
        if msg.name != self.get_name():
            self.tracker.on_log(msg.level, msg.name, msg.msg, time.time())

    def tick(self):
        self.tracker.nodes = len(self.get_node_names())
        try:
            write_atomic(self.path, self.tracker.snapshot(time.time()))
            self.warned = False
        except (OSError, IOError) as e:
            if not self.warned:
                self.get_logger().warn(
                    'cannot write %s (%s): is /run/ugv02 mounted into the container?' % (self.path, e))
                self.warned = True


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = StatusNode()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
