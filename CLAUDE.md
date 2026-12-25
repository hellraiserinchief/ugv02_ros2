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
- `src/ugv02_bringup/` (ament_python; `src/` is mounted at `/ros2_ws/src/custom_pkgs`): ROS-free logic lives in `protocol.py` (ESP32 JSON protocol and odometry) and `ina219.py` (raw i2c-dev, no smbus). The rclpy nodes are thin wrappers: `driver_node.py` (`ugv02_driver`) and `power_node.py` (`ugv02_power`: TX2 built-in INA3221 rails + thermal zones via `tegra_power.py`, which needs root sysfs access, plus an optional external INA219; it also publishes `/tx2/temperature`, and below 12.0 V for 30 s writes `/run/ugv02/shutdown.json`, which the host's `ugv02-oled` service turns into a countdown and `systemctl poweroff` (`low_battery.py`)). `fan.py` + `fan_node.py` (`ugv02_fan`) turn that into `/fan/duty` (curve, hysteresis, kick-start, fail-safe), and the driver sends it as `{"T":132}` on the board's IO4 MOSFET output (`fan_channel`), where the 12 V fan is. `fake_esp32.py` is a pty simulator for bench tests. Unit tests in `test/` cover only the ROS-free modules. The driver must not publish TF; the EKF will own `odom→base_footprint`. Code must stay **Python 3.6** compatible (container). `lidar_motor.py` stops or starts the RPLidar motor via DTR; it's also installed on the host for the udev rule. `description.py` builds the URDF from `urdf/frames.yaml` (see `ugv02/design/` below). Planned next: EKF, SLAM and Nav2 (see the roadmap in README).
- `src/ugv02_audio/` (ament_python): the `ugv02_audio` node publishes `/audio/doa` (PoseStamped yaw) and `/audio/vad`, and speaks `/tts/say` via `espeak-ng --stdin --stdout | aplay -D plughw:ArrayUAC10,0`. The ROS-free parts are `respeaker_usb.py` (XVF-3000 vendor control reads, Seeed tuning.py encoding, needs pyusb) and `tts.py` (speech queue). `respeaker_probe` prints DOA and VAD. The node tolerates a missing array or pyusb. `run_rover.sh` builds all three custom packages, and `rover.launch.py` starts the audio node unless `sim:=true` or `audio:=false`.
- `src/ugv02_display/` (ament_python): the TX2 status OLED (SH1106 128×64, `/dev/i2c-1` @0x3C). Everything except `status_node.py` is ROS-free and stdlib-only, because the host's systemd service `ugv02-oled` (`ugv02/host/ugv02-oled.service`, installed by `install_host_config.sh` as a copy in `/usr/local/lib/ugv02`) runs it on the host's Python 3.6. The service owns the display from boot. The `ugv02_status` node (started by `rover.launch.py`, `display:=false` to skip) only writes `/run/ugv02/status.json`, which `run_rover.sh` mounts. `selftest.py` exercises the whole display; stop the service before running it.
- `learn/`: numbered notes explaining the ROS 2 concepts used here, tied to this repo's files. The user is learning ROS 2 with this project, so when a change introduces a new concept (URDF, EKF, SLAM, Nav2, audio), extend or add a note.
- `ugv02/design/`: mechanical design. It holds the Waveshare reference DXF/PDF (the 30 MB reference STL is gitignored) and `shell/`, the OpenSCAD faceted shell (8 hooked + magnetic panels) plus bolted mounts, sunken lidar well and optional Kinect bracket (see its README). `shell/frames.yaml` is a symlink to `src/ugv02_bringup/urdf/frames.yaml`, the single source of the sensor mount poses. It lives in `src/` because the container mounts only `src/`. `ugv02_bringup/description.py` turns it into the URDF at launch (the image has no xacro), and `rover.launch.py` passes that to `robot_state_publisher`. Every joint is fixed and "deck" becomes `base_link`; `ugv02_urdf` prints the result. `design/power/` has the TX2 power schematic (`make_svg.py` → `tx2_power.svg`). Run `shell/render.sh` (OpenSCAD on the workstation) to export STLs (175 × 155 × 165 bed limit) and renders.
- `workstation/`: off-board operator container (x86 desktop, **podman**, not docker). It holds a `Dockerfile` (based on `osrf/ros:humble-desktop` with apt `ros-humble-*` packages, unlike the TX2), `run_rviz.sh`, its own `cyclonedds.xml`, and the RViz config `ugv02.rviz` (fixed frame `map`, with `/scan`, `/map`, `/odometry/filtered`, TF and the Nav2 panel).

## Platform constraints (important)

- The TX2 host is JetPack 4.6 / L4T r32.7.1. That is **Ubuntu 18.04 Bionic, ARM64**, with kernel 4.9. The base image is `dustynv/ros:humble-ros-base-l4t-r32.7.1`, and Humble in it is built from source at `/opt/ros/humble/install`. There are no apt `ros-humble-*` packages. To add a ROS dependency, add it to the `rosinstall_generator` list in the Dockerfile and rebuild, or build it from source in the workspace.
- Compile with **GCC-8** (`-DCMAKE_C_COMPILER=gcc-8 -DCMAKE_CXX_COMPILER=g++-8`) and `Release`.
- The image is deliberately headless. The Dockerfile deletes `rviz`, `ompl`, `nav2_mppi_controller`, `nav2_smac_planner`, `nav2_route`, `nav2_rviz_plugins` and `nav2_system_tests`, so don't pick Nav2 plugins that depend on them. Use NavFn/Theta* planners and DWB/RPP controllers. `slam_toolbox` gets a base64-embedded replacement `CMakeLists.txt`, its `rviz_` deps stripped, and karto_sdk's TBB patched to `PkgConfig::TBB`.
- Docker storage and everything large live on `/mnt/ssd` (eMMC is 32 GB).
- The two `cyclonedds.xml` files must point at each other. `ugv02/cyclonedds.xml` binds `wlan0` and peers with the workstation (`192.168.1.10`). `workstation/cyclonedds.xml` binds `enp7s0` and peers with the TX2 (`192.168.1.107`). Update both when either IP changes.

## Commands

Build the TX2 image (on the TX2, from `ugv02/`; it takes a long time):
```bash
docker build -t ugv02_humble:v1.0 ugv02/
```

Run the container. It uses host networking and is privileged, with `/dev` passed through, `src/` mounted at `/ros2_ws/src/custom_pkgs` and `/run/ugv02` shared with the host. It builds the custom packages on every start, then runs the given command or a shell:
```bash
./ugv02/run_rover.sh
./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py sim:=true   # no hardware
docker exec -it ugv02_ros2 bash      # second shell
docker stop ugv02_ros2               # sends SIGINT: ros2 launch as PID 1 ignores SIGTERM
```

At boot, `ugv02-rover.service` (`ugv02/host/`, installed by `install_host_config.sh`) runs `run_rover.sh ros2 launch ugv02_bringup rover.launch.py` once `wlan0` has an address. Run `sudo systemctl stop ugv02-rover` before starting the container by hand: both use the name `ugv02_ros2`.

`run_rover.sh` passes the DDS env with `-e` (domain fixed at 42), and `/root/.bashrc` sets it for interactive shells. To rebuild only the custom packages inside a running container:
```bash
cd /ros2_ws
colcon build --symlink-install --packages-select ugv02_bringup \
  --cmake-args -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc-8 -DCMAKE_CXX_COMPILER=g++-8
source install/setup.bash
```

Tests (no hardware needed): `colcon test --packages-select ugv02_bringup && colcon test-result --verbose`. To run a single test, use `python3 -m pytest src/custom_pkgs/ugv02_bringup/test/test_protocol.py -k odometry` from `/ros2_ws` (source `install/setup.bash` first). For an end-to-end check without the ESP32, run `ros2 run ugv02_bringup fake_esp32 --link /tmp/fake_esp32` and launch `driver.launch.py port:=/tmp/fake_esp32` (README step 2). Running the container builds as root, which leaves root-owned `__pycache__` and `.pytest_cache` folders in `src/`; they are gitignored. In this image, `ros2 run` on Python 3.6 hides a node's real error behind `signal.valid_signals` AttributeError, so debug with launch files or the installed executable directly. Installed `config/*.yaml` files are copies, so rebuild after editing them.

Workstation (`kaustubh@192.168.1.10`, Ubuntu 24.04, repo at `~/code/ros2/ugv02_ros2`; SSH from the TX2 needs no password). `run_rviz.sh` mounts the repo's `workstation/` folder at `/workstation`:
```bash
podman build -t ugv02_workstation:humble workstation/
./workstation/run_rviz.sh rviz2 -d /workstation/bringup.rviz   # DDS env passed with -e
./workstation/teleop.sh                                         # podman exec into ugv02_rviz
```

DDS/connectivity checks: `ros2 doctor`, `ros2 topic hz /scan`, `ros2 node list` (run them on both the TX2 and the workstation with matching env).

## Device conventions

- ESP32 on the UGV02 board: CH343 `1a86:55d3`, serial `5C37181948`, normally `/dev/ttyACM0`. The udev symlink is `/dev/ugv_esp32`.
- RPLidar A1 (model 24, firmware 1.25): CP2102 `10c4:ea60`, serial `0001`, normally `/dev/ttyUSB0`. The udev symlink is `/dev/rplidar`. It doesn't support the `Sensitivity` scan mode, so leave `scan_mode` unset (it uses Express, about 7 Hz).
- The udev rules and the Docker boot fix live in `ugv02/host/`. Install them with `sudo ./ugv02/host/install_host_config.sh` on the TX2 host. The driver and launch defaults assume these symlinks.
- ReSpeaker v2.0: USB `2886:0018`. It needs `/dev/snd` and `/dev/bus/usb` in the container, which `-v /dev:/dev --privileged` covers.
- Key topics: `/cmd_vel`, `/odom/wheel`, `/imu/data_raw`, `/battery_voltage`, `/scan`, `/odometry/filtered`, `/map`, `/audio/{raw,doa,vad}`, `/tts/say`.
- TF chain: `map → odom` (slam_toolbox) `→ base_footprint` (EKF) `→ base_link → {laser_frame, imu_link, respeaker_link, camera_link}` (URDF).
