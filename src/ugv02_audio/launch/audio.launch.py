"""ReSpeaker DOA/VAD + text-to-speech on its own.

    ros2 launch ugv02_audio audio.launch.py
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    config = os.path.join(get_package_share_directory('ugv02_audio'), 'config', 'audio.yaml')
    return LaunchDescription([
        Node(package='ugv02_audio', executable='ugv02_audio', name='ugv02_audio',
             output='screen', parameters=[config]),
    ])
