# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A ROS 2 Humble stack for a Waveshare UGV02 rover with a Jetson TX2 onboard. `PROJECT_PLAN.md` is the authoritative design doc (topology, topics, TF tree, hardware wiring, phased roadmap); read it before making architectural changes.

Three compute tiers talk over Wi-Fi using CycloneDDS (`RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, `ROS_DOMAIN_ID=42`):
- **ESP32 (UGV02 sub-controller):** stock Waveshare JSON-over-UART firmware at 115200 baud. `{"T":1,"L":<v_left>,"R":<v_right>}` sets wheel speeds; telemetry (encoders, ICM20948 IMU, INA219 battery) streams back. It halts the motors if commands stop arriving.
- **Jetson TX2:** runs headless in Docker. It hosts the drivers, EKF (`robot_localization`), `slam_toolbox`, Nav2 and the ReSpeaker audio. Nothing GUI-related runs here.
- **Workstation:** runs RViz2, teleop, map saving and diagnostics over DDS (`workstation/`).

## Repository layout and current state

- `ugv02/`: TX2 container assets: `Dockerfile`, `run_rover.sh`, `cyclonedds.xml`, and `extra.txt` (the hardware BOM, not code).
- `src/`: host-mounted custom ROS packages. It is **currently empty**. The planned package is `ugv02_bringup`, with the `ugv02_driver` serial bridge, the `ugv02_audio` ReSpeaker node, `urdf/ugv02.urdf.xacro`, and `hardware/slam/navigation.launch.py`. The topic and frame contracts for these are in `PROJECT_PLAN.md` §2.2.
- `workstation/`: off-board operator container (x86 desktop, **podman**, not docker). It holds a `Dockerfile` (based on `osrf/ros:humble-desktop` with apt `ros-humble-*` packages, unlike the TX2), `run_rviz.sh`, its own `cyclonedds.xml`, and the RViz config `ugv02.rviz` (fixed frame `map`, with `/scan`, `/map`, `/odometry/filtered`, TF and the Nav2 panel).

## Platform constraints (important)

- The TX2 host is JetPack 4.6 / L4T r32.7.1. That is **Ubuntu 18.04 Bionic, ARM64**, with kernel 4.9. The base image is `dustynv/ros:humble-ros-base-l4t-r32.7.1`, and Humble in it is built from source at `/opt/ros/humble/install`. There are no apt `ros-humble-*` packages. To add a ROS dependency, add it to the `rosinstall_generator` list in the Dockerfile and rebuild, or build it from source in the workspace.
- Compile with **GCC-8** (`-DCMAKE_C_COMPILER=gcc-8 -DCMAKE_CXX_COMPILER=g++-8`) and `Release`.
- The image is deliberately headless. The Dockerfile deletes `rviz`, `ompl`, `nav2_mppi_controller`, `nav2_smac_planner`, `nav2_route`, `nav2_rviz_plugins` and `nav2_system_tests`, so don't pick Nav2 plugins that depend on them. Use NavFn/Theta* planners and DWB/RPP controllers. `slam_toolbox` gets a base64-embedded replacement `CMakeLists.txt`, its `rviz_` deps stripped, and karto_sdk's TBB patched to `PkgConfig::TBB`.
- Docker storage and everything large live on `/mnt/ssd` (eMMC is 32 GB).
- The two `cyclonedds.xml` files must point at each other. `ugv02/cyclonedds.xml` binds `wlan0` and peers with the workstation (`192.168.1.110`). `workstation/cyclonedds.xml` binds `wlp4s0` and peers with the TX2 (`192.168.1.107`). Update both when either IP changes.

## Commands

Build the TX2 image (on the TX2, from `ugv02/`; it takes a long time):
```bash
docker build -t ugv02_humble:v1.0 ugv02/
```

Run the container. It uses host networking and is privileged, with `/dev` passed through and `src/` mounted at `/ros2_ws/src/custom_pkgs`:
```bash
./ugv02/run_rover.sh
```

Inside the container, the env (ROS setup, CycloneDDS, domain 42) is set in `/root/.bashrc`. To build only the custom packages:
```bash
cd /ros2_ws
colcon build --symlink-install --packages-select ugv02_bringup \
  --cmake-args -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc-8 -DCMAKE_CXX_COMPILER=g++-8
source install/setup.bash
```

Tests: the image builds with `-DBUILD_TESTING=OFF`, and no tests exist yet. For a single package use `colcon test --packages-select <pkg> && colcon test-result --verbose`.

Workstation (on the operator PC, not the TX2). `run_rviz.sh` mounts `$HOME/code/ros2/ugv02_workstation` at `/workstation`, so the repo's `workstation/` folder has to be at that path or the script edited:
```bash
podman build -t ugv02_workstation:humble workstation/
./workstation/run_rviz.sh
# inside the container:
rviz2 -d /workstation/ugv02.rviz
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

DDS/connectivity checks: `ros2 doctor`, `ros2 topic hz /scan`, `ros2 node list` (run them on both the TX2 and the workstation with matching env).

## Device conventions

- ESP32: `/dev/ttyUSB0` or `/dev/ttyACM0`. The preferred udev symlink is `/dev/ugv_esp32`.
- RPLidar A1: `/dev/ttyUSB1`. The preferred symlink is `/dev/rplidar`.
- ReSpeaker v2.0: USB `2886:0018`. It needs `/dev/snd` and `/dev/bus/usb` in the container, which `-v /dev:/dev --privileged` covers.
- Key topics: `/cmd_vel`, `/odom/wheel`, `/imu/data_raw`, `/battery_voltage`, `/scan`, `/odometry/filtered`, `/map`, `/audio/{raw,doa,vad}`, `/tts/say`.
- TF chain: `map → odom` (slam_toolbox) `→ base_footprint` (EKF) `→ base_link → {laser_frame, imu_link, respeaker_link, camera_link}` (URDF).
