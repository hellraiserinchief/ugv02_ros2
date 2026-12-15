"""Rover base bringup on the TX2: ESP32 driver + TX2 power/thermal monitor.

    ros2 launch ugv02_bringup rover.launch.py                  # real ESP32 (port from driver.yaml)
    ros2 launch ugv02_bringup rover.launch.py port:=/dev/ttyUSB0
    ros2 launch ugv02_bringup rover.launch.py sim:=true        # simulated ESP32, no hardware
    ros2 launch ugv02_bringup rover.launch.py power:=false     # skip the TX2 power/thermal monitor
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, LogInfo, OpaqueFunction,
                            TimerAction)
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

SIM_PORT = '/tmp/fake_esp32'


def _truthy(value):
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _setup(context):
    share = get_package_share_directory('ugv02_bringup')
    sim = _truthy(LaunchConfiguration('sim').perform(context))
    port = LaunchConfiguration('port').perform(context)
    use_power = _truthy(LaunchConfiguration('power').perform(context))

    driver_params = [os.path.join(share, 'config', 'driver.yaml')]
    actions = []
    if sim:
        if port and port != SIM_PORT:
            # Never let the simulator create its pty link over a real device path.
            actions.append(LogInfo(msg='sim:=true: ignoring port:=%s, using %s'
                                   % (port, SIM_PORT)))
        port = SIM_PORT
    if port:
        driver_params.append({'port': port})
    driver = Node(package='ugv02_bringup', executable='ugv02_driver', name='ugv02_driver',
                  output='screen', parameters=driver_params)

    if sim:
        exe = os.path.join(os.path.dirname(os.path.dirname(share)), 'lib',
                           'ugv02_bringup', 'fake_esp32')
        actions.append(ExecuteProcess(cmd=[exe, '--link', port], output='screen',
                                      name='fake_esp32'))
        # Give the simulator a moment to create the pty link.
        actions.append(TimerAction(period=1.0, actions=[driver]))
    else:
        actions.append(driver)

    if use_power:
        actions.append(Node(package='ugv02_bringup', executable='ugv02_power',
                            name='ugv02_power', output='screen',
                            parameters=[os.path.join(share, 'config', 'power.yaml')]))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('sim', default_value='false',
                              description='true = run fake_esp32 instead of the real ESP32'),
        DeclareLaunchArgument('port', default_value='',
                              description='ESP32 serial port (empty = driver.yaml, or the '
                                          'simulator link when sim:=true)'),
        DeclareLaunchArgument('power', default_value='true',
                              description='also start the TX2 power/thermal monitor (ugv02_power)'),
        OpaqueFunction(function=_setup),
    ])
