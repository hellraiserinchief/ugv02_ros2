"""Rover bringup on the TX2: robot description (URDF), ESP32 driver, RPLidar, TX2 power/thermal
monitor, fan control, ReSpeaker audio, OLED status feed.

    ros2 launch ugv02_bringup rover.launch.py                  # real ESP32 + lidar (udev names)
    ros2 launch ugv02_bringup rover.launch.py port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0
    ros2 launch ugv02_bringup rover.launch.py lidar:=false     # no lidar
    ros2 launch ugv02_bringup rover.launch.py sim:=true        # simulated ESP32, no lidar, no audio
    ros2 launch ugv02_bringup rover.launch.py power:=false     # skip the TX2 power/thermal monitor
    ros2 launch ugv02_bringup rover.launch.py fan:=false       # skip the temperature fan control
    ros2 launch ugv02_bringup rover.launch.py description:=false  # skip robot_state_publisher (URDF)
    ros2 launch ugv02_bringup rover.launch.py audio:=false     # skip the ReSpeaker node
    ros2 launch ugv02_bringup rover.launch.py display:=false   # skip the OLED status feed
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, LogInfo, OpaqueFunction,
                            RegisterEventHandler, TimerAction)
from launch.event_handlers import OnProcessExit
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from ugv02_bringup.description import build_urdf, load_frames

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
    if _truthy(LaunchConfiguration('description').perform(context)):
        # URDF from urdf/frames.yaml; all joints fixed -> /tf_static, /robot_description.
        kinect = _truthy(LaunchConfiguration('kinect').perform(context))
        urdf = build_urdf(load_frames(os.path.join(share, 'urdf', 'frames.yaml')), kinect=kinect)
        actions.append(Node(package='robot_state_publisher', executable='robot_state_publisher',
                            name='robot_state_publisher', output='screen',
                            parameters=[{'robot_description': urdf}]))
    if sim:
        if port and port != SIM_PORT:
            # Never let the simulator create its pty link over a real device path.
            actions.append(LogInfo(msg='sim:=true: ignoring port:=%s, using %s'
                                   % (port, SIM_PORT)))
        port = SIM_PORT
    if port:
        driver_params.append({'port': port})
    if not _truthy(LaunchConfiguration('fan').perform(context)):
        driver_params.append({'fan_channel': ''})   # no controller: leave IO4/IO5 alone
    driver = Node(package='ugv02_bringup', executable='ugv02_driver', name='ugv02_driver',
                  output='screen', parameters=driver_params)

    lib = os.path.join(os.path.dirname(os.path.dirname(share)), 'lib', 'ugv02_bringup')
    if sim:
        exe = os.path.join(lib, 'fake_esp32')
        actions.append(ExecuteProcess(cmd=[exe, '--link', port], output='screen',
                                      name='fake_esp32'))
        # Give the simulator a moment to create the pty link.
        actions.append(TimerAction(period=1.0, actions=[driver]))
    else:
        actions.append(driver)

    lidar = LaunchConfiguration('lidar').perform(context).strip().lower()
    if (not sim) if lidar in ('', 'auto') else _truthy(lidar):
        # Like rplidar_ros' rplidar_a1_launch.py, with our frame name.
        lidar_port = LaunchConfiguration('lidar_port').perform(context)
        lidar_node = Node(
            package='rplidar_ros', executable='rplidar_node', name='rplidar_node',
            output='screen',
            parameters=[{
                'channel_type': 'serial',
                'serial_port': lidar_port,
                'serial_baudrate': 115200,
                'frame_id': 'laser_frame',
                'inverted': False,
                'angle_compensate': True,
                # No scan_mode: the lidar uses its typical mode (Express on this
                # A1, firmware 1.25). 'Sensitivity' from rplidar_a1_launch.py is
                # not supported by it and makes the node exit.
            }])
        actions.append(lidar_node)
        # rplidar_node stops the motor itself on Ctrl-C / docker stop. If it
        # exits on its own (crash, failed start) this stops the motor. Launch
        # skips the hook during its own shutdown, so it never races that path.
        actions.append(RegisterEventHandler(OnProcessExit(
            target_action=lidar_node,
            on_exit=[ExecuteProcess(cmd=[os.path.join(lib, 'lidar_motor'), 'stop', lidar_port],
                                    output='screen', name='lidar_motor_stop')])))

    if use_power:
        actions.append(Node(package='ugv02_bringup', executable='ugv02_power',
                            name='ugv02_power', output='screen',
                            parameters=[os.path.join(share, 'config', 'power.yaml')]))

    if _truthy(LaunchConfiguration('fan').perform(context)):
        if not use_power:
            actions.append(LogInfo(msg='fan:=true with power:=false: no /tx2/temperature, '
                                       'so ugv02_fan runs the fan at its fail-safe duty'))
        actions.append(Node(package='ugv02_bringup', executable='ugv02_fan',
                            name='ugv02_fan', output='screen',
                            parameters=[os.path.join(share, 'config', 'fan.yaml')]))

    audio = LaunchConfiguration('audio').perform(context).strip().lower()
    if (not sim) if audio in ('', 'auto') else _truthy(audio):
        # Tolerates a missing ReSpeaker: it retries the USB side and only fails to speak.
        audio_share = get_package_share_directory('ugv02_audio')
        actions.append(Node(package='ugv02_audio', executable='ugv02_audio',
                            name='ugv02_audio', output='screen',
                            parameters=[os.path.join(audio_share, 'config', 'audio.yaml')]))

    if _truthy(LaunchConfiguration('display').perform(context)):
        # Writes /run/ugv02/status.json for the host's ugv02-oled service; never fails the launch.
        actions.append(Node(package='ugv02_display', executable='ugv02_status',
                            name='ugv02_status', output='screen'))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('description', default_value='true',
                              description='publish the URDF and fixed frames (robot_state_publisher)'),
        DeclareLaunchArgument('kinect', default_value='false',
                              description='include kinect_link in the URDF'),
        DeclareLaunchArgument('sim', default_value='false',
                              description='true = run fake_esp32 instead of the real ESP32'),
        DeclareLaunchArgument('port', default_value='',
                              description='ESP32 serial port (empty = driver.yaml, or the '
                                          'simulator link when sim:=true)'),
        DeclareLaunchArgument('lidar', default_value='auto',
                              description='start the RPLidar A1: auto = yes unless sim:=true'),
        DeclareLaunchArgument('lidar_port', default_value='/dev/rplidar',
                              description='RPLidar serial port (udev symlink, or /dev/ttyUSB0)'),
        DeclareLaunchArgument('power', default_value='true',
                              description='also start the TX2 power/thermal monitor (ugv02_power)'),
        DeclareLaunchArgument('fan', default_value='true',
                              description='set the 12 V fan speed from the TX2 temperature '
                                          '(ugv02_fan -> /fan/duty -> ugv02_driver T:132)'),
        DeclareLaunchArgument('audio', default_value='auto',
                              description='start the ReSpeaker DOA/VAD + /tts/say node '
                                          '(ugv02_audio): auto = yes unless sim:=true'),
        DeclareLaunchArgument('display', default_value='true',
                              description='write robot status for the TX2 OLED (ugv02_status)'),
        OpaqueFunction(function=_setup),
    ])
