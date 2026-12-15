"""Launch ugv02_power with config/power.yaml.

`i2c_bus:=...` overrides the YAML value only when given; otherwise the YAML wins.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _node(context):
    config = os.path.join(get_package_share_directory('ugv02_bringup'), 'config', 'power.yaml')
    params = [config]
    value = LaunchConfiguration('i2c_bus').perform(context)
    if value:
        params.append({'i2c_bus': int(value)})
    return [Node(package='ugv02_bringup', executable='ugv02_power', name='ugv02_power',
                 output='screen', parameters=params)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('i2c_bus', default_value='',
                              description='TX2 I2C bus number (empty = use config/power.yaml)'),
        OpaqueFunction(function=_node),
    ])
