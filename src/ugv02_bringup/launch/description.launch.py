"""robot_state_publisher with the URDF generated from urdf/frames.yaml.

    ros2 launch ugv02_bringup description.launch.py               # alone (also in rover.launch.py)
    ros2 launch ugv02_bringup description.launch.py kinect:=true  # with kinect_link

All joints are fixed, so robot_state_publisher publishes them once on
/tf_static and the URDF on /robot_description (RViz's RobotModel reads it).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from ugv02_bringup.description import build_urdf, load_frames


def _truthy(value):
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def description_node(kinect=False):
    share = get_package_share_directory('ugv02_bringup')
    urdf = build_urdf(load_frames(os.path.join(share, 'urdf', 'frames.yaml')), kinect=kinect)
    return Node(package='robot_state_publisher', executable='robot_state_publisher',
                name='robot_state_publisher', output='screen',
                parameters=[{'robot_description': urdf}])


def _setup(context):
    return [description_node(_truthy(LaunchConfiguration('kinect').perform(context)))]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('kinect', default_value='false',
                              description='include kinect_link (once the Kinect lite is fitted)'),
        OpaqueFunction(function=_setup),
    ])
