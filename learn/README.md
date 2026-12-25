# Learning ROS 2 with this rover

These notes explain the concepts behind everything in this repo. Each note covers:
- **the idea**, in plain words;
- **where it is in this repo**, with files you can open;
- **try it**, with commands to run yourself on the TX2 or the workstation.

Read them in order the first time. Later ones build on earlier ones.

| # | Note | You'll understand |
| --- | --- | --- |
| 1 | [Nodes, topics and messages](01-nodes-topics-messages.md) | what a ROS 2 system is made of, and the `ros2` command line |
| 2 | [Parameters](02-parameters.md) | how nodes are configured without code changes (`driver.yaml`) |
| 3 | [Packages, colcon and workspaces](03-packages-and-colcon.md) | how `ugv02_bringup` is built, installed and found |
| 4 | [Launch files](04-launch-files.md) | how `rover.launch.py` starts several nodes with options |
| 5 | [DDS, domains and networking](05-dds-and-networking.md) | how the TX2 and the workstation find each other over Wi-Fi |
| 6 | [Quality of Service (QoS)](06-qos.md) | why some subscriptions get no data, and reliable vs best effort |
| 7 | [Coordinate frames and TF](07-tf-and-frames.md) | `map`, `odom`, `base_footprint`, and why RViz dropped the lidar scans |
| 8 | [Standard messages, units and covariance](08-standard-messages.md) | `Odometry`, `Imu`, `LaserScan`, `BatteryState`, diagnostics |
| 9 | [Driving safely: cmd_vel and watchdogs](09-cmd-vel-and-safety.md) | teleop, speed limits, the stop timeout, and why driving stuttered |
| 10 | [Talking to hardware](10-hardware-interfaces.md) | serial ports, the ESP32 JSON protocol, udev, DTR, I2C and sysfs |
| 11 | [Containers for ROS](11-containers.md) | the Docker/podman setup, mounts, host networking, signals |
| 12 | [Audio: the ReSpeaker](12-audio-respeaker.md) | ALSA sound cards, channels, DOA and VAD |
| 13 | [Outside ROS: host services and the status display](13-host-services-and-display.md) | systemd, sharing a folder with the container, `/rosout`, the OLED |
| 14 | [A control loop: temperature → fan speed](14-fan-control.md) | sensor → controller → actuator nodes, PWM through a MOSFET, hysteresis, fail-safes, live parameters |
| 15 | [URDF and robot_state_publisher](15-urdf.md) | links and fixed joints, `/tf_static`, the optical frame, the URDF generated from `frames.yaml` |

Coming up, with notes added as we build them: the EKF (`robot_localization`), SLAM (`slam_toolbox`), and Nav2.

## How to use these notes

- **Run the "Try it" steps yourself.** Reading `ros2 topic echo` output teaches more than reading about it.
- **Start the rover in simulation** when you don't want hardware. On the TX2: `./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py sim:=true`. Then open a second shell with `docker exec -it ugv02_ros2 bash`.
- **Break things on purpose.** Change a parameter, a QoS setting or a frame name, and watch what fails and how ROS reports it.
- **Official docs:** the [ROS 2 Humble tutorials](https://docs.ros.org/en/humble/Tutorials.html) cover the same ground in more depth. The "Beginner: CLI tools" and "Beginner: Client libraries" sections match notes 1–4.
