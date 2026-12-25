"""ugv02_fan: TX2 temperature -> speed of the 12 V fan on the rover board.

Subscribes /tx2/temperature (sensor_msgs/Temperature, the hottest TX2 thermal
zone, from ugv02_power) and publishes /fan/duty (std_msgs/Float32, 0..1) once
per period. ugv02_driver turns /fan/duty into the ESP32's {"T":132,...}
command. The curve, hysteresis, kick-start and fail-safe live in fan.py.

Manual override at runtime (a parameter, read on every tick):
    ros2 param set /ugv02_fan manual_duty 0.6    # fixed 60 %
    ros2 param set /ugv02_fan manual_duty -1.0   # back to the temperature curve
"""

import time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from sensor_msgs.msg import Temperature
from std_msgs.msg import Float32

from ugv02_bringup.fan import FanCurve


class Ugv02Fan(Node):

    def __init__(self):
        super().__init__('ugv02_fan')
        p = self.declare_parameter
        self.curve = FanCurve(
            temp_on=p('temp_on', 50.0).value,
            temp_full=p('temp_full', 70.0).value,
            min_duty=p('min_duty', 0.4).value,
            hysteresis=p('hysteresis', 4.0).value,
            kick_duty=p('kick_duty', 1.0).value,
            kick_s=p('kick_s', 2.0).value,
            stale_s=p('stale_s', 5.0).value,
            failsafe_duty=p('failsafe_duty', 1.0).value)
        rate = float(p('rate', 1.0).value)
        if rate <= 0:
            raise ValueError('rate must be > 0')
        p('manual_duty', -1.0)   # < 0 = follow the curve
        self.last_reason = None

        self.duty_pub = self.create_publisher(Float32, 'fan/duty', 10)
        self.create_subscription(Temperature, 'tx2/temperature', self.on_temperature, 10)
        self.create_timer(1.0 / rate, self.tick)
        c = self.curve
        self.get_logger().info(
            'fan curve: off < %.0f C, %d%% at %.0f C -> 100%% at %.0f C, hysteresis %.1f C'
            % (c.temp_on, round(c.min_duty * 100), c.temp_on, c.temp_full, c.hysteresis))

    def on_temperature(self, msg):
        self.curve.on_temperature(msg.temperature, time.monotonic())

    def tick(self):
        manual = float(self.get_parameter('manual_duty').value)
        duty = self.curve.update(time.monotonic(), manual if manual >= 0.0 else None)
        if duty is None:
            return   # no temperature yet; the driver leaves the fan alone
        self.duty_pub.publish(Float32(data=float(duty)))
        reason = self.curve.reason
        if reason != self.last_reason:
            t = self.curve.t_eff
            msg = 'fan %d%% (%s%s)' % (round(duty * 100), reason,
                                       '' if t is None else ', %.1f C' % t)
            if reason == 'stale':
                self.get_logger().warn(msg + ': no /tx2/temperature, is ugv02_power running?')
            else:
                self.get_logger().info(msg)
            self.last_reason = reason


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = Ugv02Fan()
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
