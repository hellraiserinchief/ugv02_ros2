"""ROS 2 node for the ReSpeaker Mic Array v2.0 on the UGV02.

Publishes
  /audio/doa  geometry_msgs/PoseStamped  direction of arrival as a yaw in
                                         frame_id (respeaker_link); RViz shows it as an arrow
  /audio/vad  std_msgs/Bool              true while voice is detected
Subscribes
  /tts/say    std_msgs/String            text to speak through the ReSpeaker's jack

The USB control interface is polled at poll_rate. If the array (or pyusb) is
missing the node keeps running, speaks if it can, and retries every
usb_retry seconds. Thin wrapper: the logic is in respeaker_usb.py and tts.py.
"""
import functools
import math
import shutil

import rclpy
from geometry_msgs.msg import PoseStamped
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node
from std_msgs.msg import Bool, String

try:
    from rclpy.executors import ExternalShutdownException
except ImportError:  # older rclpy
    class ExternalShutdownException(Exception):
        pass

from ugv02_audio.respeaker_usb import doa_to_yaw, find_device
from ugv02_audio.tts import Speaker, run_pipeline, tts_commands


class Ugv02Audio(Node):

    def __init__(self):
        super().__init__('ugv02_audio')
        p = self.declare_parameter
        # Numbers accept either 90 or 90.0 (dynamic typing, then cast), so a
        # YAML value without ".0" can't crash the node at startup.
        any_type = ParameterDescriptor(dynamic_typing=True)

        def num(name, default, cast):
            return cast(p(name, default, any_type).value)

        self.device = p('device', 'plughw:ArrayUAC10,0').value
        self.voice = p('voice', 'en').value
        self.speed = num('speed', 140, int)
        self.amplitude = num('amplitude', 130, int)
        self.max_queue = max(1, num('max_queue', 5, int))
        self.poll_rate = num('poll_rate', 10.0, float)
        self.usb_retry = num('usb_retry', 5.0, float)
        self.frame_id = p('frame_id', 'respeaker_link').value
        self.doa_offset_deg = num('doa_offset_deg', 0.0, float)
        self.doa_reverse = p('doa_reverse', False).value
        if self.poll_rate <= 0.0:
            raise ValueError('poll_rate must be > 0, got %r' % self.poll_rate)
        self.closing = False

        self.doa_pub = self.create_publisher(PoseStamped, 'audio/doa', 10)
        self.vad_pub = self.create_publisher(Bool, 'audio/vad', 10)
        self.create_subscription(String, 'tts/say', self.on_say, 10)

        espeak_cmd, aplay_cmd = tts_commands(self.voice, self.speed, self.amplitude,
                                             self.device)
        self.speaker = Speaker(
            functools.partial(run_pipeline, espeak_cmd=espeak_cmd, aplay_cmd=aplay_cmd),
            on_error=self.on_tts_error,
            max_queue=self.max_queue)
        if shutil.which('espeak-ng') is None or shutil.which('aplay') is None:
            self.get_logger().error('espeak-ng or aplay not found: /tts/say will fail '
                                    '(rebuild the image, Dockerfile steps 7-8)')

        self.mic = None
        self.next_usb_try = 0.0
        self.usb_warned = False
        self.connected_once = False
        self.create_timer(1.0 / self.poll_rate, self.poll)
        self.get_logger().info('speaking on %s; polling the array at %.1f Hz'
                               % (self.device, self.poll_rate))

    def on_say(self, msg):
        text = msg.data.strip()
        if not text:
            self.get_logger().warn('tts: ignored empty text')
        elif self.speaker.say(text):
            self.get_logger().info('say: "%s"' % text[:80])
        else:
            self.get_logger().warn('tts: dropped, %d sentences already queued' % self.max_queue)

    def on_tts_error(self, msg):
        # Runs on the speech thread; skip once the node is being destroyed.
        if not self.closing:
            self.get_logger().error('tts: %s' % msg)

    def now_s(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def connect(self):
        if self.now_s() < self.next_usb_try:
            return
        self.next_usb_try = self.now_s() + self.usb_retry
        try:
            self.mic = find_device()
        except ImportError:
            self.mic = None
            reason = 'pyusb is not installed'
        except Exception as e:  # e.g. usb backend errors
            self.mic = None
            reason = repr(e)
        else:
            reason = 'ReSpeaker 2886:0018 not found'
        # "connected" is logged after the first successful read (in poll), so a
        # device that enumerates but never answers can't flap the log.
        if self.mic is None and not self.usb_warned:
            self.usb_warned = True
            self.get_logger().warn('%s: no DOA/VAD, retrying every %.0f s'
                                   % (reason, self.usb_retry))

    def poll(self):
        if self.mic is None:
            self.connect()
            if self.mic is None:
                return
        try:
            angle = self.mic.doa()
            active = self.mic.voice_active()
        except Exception as e:  # unplugged, USB error
            if not self.usb_warned:
                self.usb_warned = True
                self.get_logger().warn('ReSpeaker read failed (%r): no DOA/VAD, retrying '
                                       'every %.0f s' % (e, self.usb_retry))
            self.mic = None
            return
        if self.usb_warned or not self.connected_once:
            self.usb_warned = False
            self.connected_once = True
            self.get_logger().info('ReSpeaker USB control connected')

        pose = PoseStamped()
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.header.frame_id = self.frame_id
        yaw = doa_to_yaw(angle, self.doa_offset_deg, self.doa_reverse)
        pose.pose.orientation.z = math.sin(yaw / 2.0)  # rotation about z only
        pose.pose.orientation.w = math.cos(yaw / 2.0)
        self.doa_pub.publish(pose)
        self.vad_pub.publish(Bool(data=active))

    def shutdown(self):
        self.closing = True
        self.speaker.close(timeout=1.0)


def main(args=None):
    rclpy.init(args=args)
    node = Ugv02Audio()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        try:
            node.shutdown()
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except KeyboardInterrupt:
            pass  # a second Ctrl-C (terminal + launch both send SIGINT)


if __name__ == '__main__':
    main()
