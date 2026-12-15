"""Launch ugv02_driver with config/driver.yaml.

`port:=...` overrides the YAML value only when given; otherwise the YAML wins.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _node(context):
    config = os.path.join(get_package_share_directory('ugv02_bringup'), 'config', 'driver.yaml')
    params = [config]
    value = LaunchConfiguration('port').perform(context)
    if value:
        params.append({'port': value})
    return [Node(package='ugv02_bringup', executable='ugv02_driver', name='ugv02_driver',
                 output='screen', parameters=params)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('port', default_value='',
                              description='ESP32 serial port (empty = use config/driver.yaml)'),
        OpaqueFunction(function=_node),
    ])
