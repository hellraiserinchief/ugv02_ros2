# ugv02_ros2

ROS 2 Humble stack for a Waveshare UGV02 rover. A Jetson TX2 on the rover runs the stack headless in a container. A desktop workstation runs RViz2 and teleop. The two talk over Wi-Fi using CycloneDDS (`ROS_DOMAIN_ID=42`).

The full design is in [PROJECT_PLAN.md](PROJECT_PLAN.md): architecture, topics, TF tree, hardware wiring and the phased roadmap. [ugv02/extra.txt](ugv02/extra.txt) lists the remaining parts still to buy for the build.

## Layout

| Path | Runs on | Contents |
| --- | --- | --- |
| `ugv02/` | Jetson TX2 (L4T r32.7.1, arm64, Docker) | Image with Humble built from source: CycloneDDS, robot_localization, slam_toolbox, Nav2 (headless), rplidar_ros and audio tools |
| `workstation/` | Operator PC (x86, podman) | RViz2, Nav2 RViz plugins, teleop and joy |
| `src/` | Mounted into the TX2 container | Custom ROS packages: `ugv02_bringup` (ESP32 serial driver, TX2 power monitor, launch files) |

## Rover (Jetson TX2)

```bash
docker build -t ugv02_humble:v1.0 ugv02/   # long: builds the ROS workspace from source
./ugv02/run_rover.sh                       # host network, privileged, /dev passed through
```

`run_rover.sh` uses absolute paths under `/mnt/ssd/ugv02_ros2`, so clone the repo there on the TX2. If `src/` doesn't exist yet, Docker creates it as root.

Inside the container the ROS and DDS environment is set up from `~/.bashrc`. `src/` is mounted at `/ros2_ws/src/custom_pkgs`:

```bash
cd /ros2_ws && colcon build --symlink-install --packages-select <pkg> \
  --cmake-args -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc-8 -DCMAKE_CXX_COMPILER=g++-8
```

Audio check (needs the ReSpeaker plugged in): `arecord -l`, `aplay -l`.

## Workstation

```bash
podman build -t ugv02_workstation:humble workstation/
./workstation/run_rviz.sh
# inside the container:
rviz2 -d /workstation/ugv02.rviz
# teleop in a second shell:
podman exec -it ugv02_rviz bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

`run_rviz.sh` mounts `$HOME/code/ros2/ugv02_workstation` at `/workstation`. Clone or link the `workstation/` folder to that path, or edit the script.

## Bringup and testing

The steps run in order. Steps 1 and 2 need no hardware beyond the TX2. Step 3 needs the INA219 wired, and step 4 needs the ESP32.

### Step 0: Network and IP assumptions

The rover and the workstation find each other by unicast peer IP, so these values must match your network:

| Setting | Current value | Where it is set |
| --- | --- | --- |
| TX2 Wi-Fi IP / interface | `192.168.1.107` on `wlan0` | IP: `workstation/cyclonedds.xml` (`<Peer>`). Interface: `ugv02/cyclonedds.xml` (`<NetworkInterface>`) |
| Workstation Wi-Fi IP / interface | `192.168.1.110` on `wlp4s0` | IP: `ugv02/cyclonedds.xml` (`<Peer>`). Interface: `workstation/cyclonedds.xml` (`<NetworkInterface>`) |
| Subnet | both on the same `192.168.1.0/24` Wi-Fi | your router |
| DDS domain | `ROS_DOMAIN_ID=42`, `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` | `ugv02/Dockerfile` and `workstation/Dockerfile` (`.bashrc`) |

To change them:

1. On each machine, run `ip -br -4 a` and note the Wi-Fi interface name and IPv4 address.
2. In `ugv02/cyclonedds.xml`, set `<NetworkInterface name=...>` to the TX2 interface and `<Peer address=...>` to the **workstation** IP.
3. In `workstation/cyclonedds.xml`, set `<NetworkInterface name=...>` to the workstation interface and `<Peer address=...>` to the **TX2** IP.
4. Restart both containers. No image rebuild is needed: `run_rover.sh` bind-mounts `ugv02/cyclonedds.xml` over the copy in the image, and `run_rviz.sh` mounts the workstation folder.
5. Give both machines DHCP reservations on the router, so the IPs don't change between boots.

To check: start any node on one side (for example `ros2 run demo_nodes_cpp talker`) and run `ros2 node list` on the other. `ros2 doctor --report` shows the active RMW and network settings. Keep the `127.0.0.1` peer; local nodes need it.

### Step 1: Build and unit-test `ugv02_bringup` (on the TX2)

```bash
./ugv02/run_rover.sh                       # opens a shell in the container
cd /ros2_ws
colcon build --symlink-install --packages-select ugv02_bringup
source install/setup.bash
colcon test --packages-select ugv02_bringup && colcon test-result --verbose
```

`run_rover.sh` uses `--rm`, so the build is lost when the container exits. Rebuild after each start; it takes about 10 s. For a second shell in the running container, use `docker exec -it ugv02_ros2 bash`; its `.bashrc` sources the workspace.

The launch files read `config/*.yaml` from the install space. These are copies, even with `--symlink-install`, so after editing a YAML file in `src/`, rerun `colcon build` and relaunch. Launch arguments such as `port:=` or `i2c_bus:=` override the YAML only when you pass them.

In this image, `ros2 run` (Python 3.6) hides a node's real error behind `AttributeError: module 'signal' has no attribute 'valid_signals'` when the node exits with an error. To see the real error, use the launch files or run `/ros2_ws/install/ugv02_bringup/lib/ugv02_bringup/<exe>` directly.

The tests cover the JSON protocol encoding and parsing (including garbage and NaN/Inf input), scaling to SI units, speed clamping, wheel odometry, and INA219 register decoding. They need no hardware.

### Step 2: Bench-test the driver against the simulated ESP32 (no hardware)

`fake_esp32` creates a pseudo-terminal that behaves like the ESP32. It streams `T:1001` feedback at 20 Hz, turns the velocity commands it receives into odometer counts, and logs every command.

```bash
# shell 1
ros2 run ugv02_bringup fake_esp32 --link /tmp/fake_esp32
# shell 2
ros2 launch ugv02_bringup driver.launch.py port:=/tmp/fake_esp32
# shell 3
ros2 topic hz /odom/wheel                    # ~20 Hz
ros2 topic echo --once /battery_voltage      # ~11.8
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}"
ros2 topic echo /odom/wheel                  # x increases, twist.linear.x ~0.2
```

What to expect:
- Shell 1 logs `{"T":13,"X":0.2,"Z":0.0}` for each command.
- When you stop the publisher, the driver logs `cmd_vel timeout: stopping base` about 0.5 s after the last message, and the simulator receives `X:0.0`.
- Speeds above `max_linear` (0.4 m/s) are clamped.

### Step 3: TX2 power monitor (INA219 on the TX2's I2C)

Wiring: the INA219 sits in the TX2 supply line after the battery, with `VIN+` on the battery side and `VIN-` on the TX2 side. Power the module from 3.3 V on J21 pin 1 and ground it on pin 6. Connect SDA to J21 pin 3 and SCL to J21 pin 5; these are `/dev/i2c-1`.

```bash
# on the TX2 host or in the container
i2cdetect -y -r 1                            # expect 40 (or 41/44/45 with address jumpers)
ros2 launch ugv02_bringup power.launch.py    # add i2c_bus:=N if it is on another bus
ros2 topic echo /tx2/battery                 # voltage (V), current (A, negative = discharging)
```

- Settings are in `config/power.yaml`: `address`, `shunt_ohms` (0.1 on common modules) and `low_voltage_warn` (12.0 V suits 4S LiFePO4; use about 9.0 V for 3S).
- Don't use bus 0. The kernel's `ina3221x` driver already owns addresses 0x40–0x43 there.
- If the module isn't wired yet, the node logs a warning every 30 s and keeps retrying.

### Step 4: Driver on the real ESP32

1. Connect the UGV02's ESP32 USB port to the TX2, with the battery on and the **wheels off the ground**.
2. Find the port: `ls /dev/ttyUSB* /dev/ttyACM*`. The RPLidar also appears as a `ttyUSB` device, so check `dmesg | tail` while plugging in.
3. Start the driver with `ros2 launch ugv02_bringup driver.launch.py port:=/dev/ttyUSB0`, or set `port` in `config/driver.yaml` and rebuild.
4. Check the feedback:
   - `ros2 topic hz /odom/wheel` should be about 20 Hz.
   - `/imu/data_raw` should show z ≈ 9.8 m/s² at rest.
   - `/battery_voltage` should match the pack voltage.
5. Drive from the workstation (`teleop_twist_keyboard`) with small speeds first.
6. Calibrate:
   - Drive 1 m straight and compare `/odom/wheel` x. Each odometer count is 1 cm.
   - Spin 360° in place and adjust `track_width` in `config/driver.yaml` until the odometry yaw matches; rebuild and relaunch after each change. Skid-steer usually needs a larger value than the physical track.
7. If no topics publish, look for `unparsed ESP32 line` warnings, which show the raw lines the driver rejected. One at startup (a partial line or boot text) is harmless. A steady stream means the firmware's feedback format differs from what the parser expects. If commands are ignored, check that the firmware accepts `T:13`. Otherwise set `cmd_mode: wheel` to send per-side `T:1` speeds instead.

Topics:

| Topic | Type | Notes |
| --- | --- | --- |
| `/cmd_vel` (sub, driver) | `geometry_msgs/Twist` | clamped to `max_linear` / `max_angular`; a stop is sent after `cmd_timeout` without commands |
| `/odom/wheel` | `nav_msgs/Odometry` | `odom` → `base_footprint`. **No TF is published**: the EKF owns that transform |
| `/imu/data_raw` | `sensor_msgs/Imu` | accel + gyro, frame `imu_link`, no orientation |
| `/imu/mag` | `sensor_msgs/MagneticField` | Tesla |
| `/battery_voltage` | `std_msgs/Float32` | UGV02 pack voltage, from the ESP32 |
| `/tx2/battery` | `sensor_msgs/BatteryState` | TX2 supply, from the INA219 (`ugv02_power`) |

If the ESP32 stops streaming for 1 s (for example after a reboot), the driver resends the startup commands. If the serial port disappears, it reconnects.

### Remaining roadmap

1. ~~ESP32 serial driver and TX2 power monitor~~ (done, pending the hardware check in step 4)
2. `urdf/ugv02.urdf.xacro` + `robot_state_publisher` (`base_footprint → base_link → laser_frame / imu_link / respeaker_link`)
3. `hardware.launch.py`: driver, power monitor, robot_state_publisher and `rplidar_ros`, plus udev symlinks `/dev/ugv_esp32` and `/dev/rplidar`. Match by serial number, because both may be CP210x devices.
4. `robot_localization` EKF: `/odom/wheel` + `/imu/data_raw` → `/odometry/filtered` and `odom → base_footprint`. Take yaw rate from the gyro.
5. `slam.launch.py` (slam_toolbox async): map with teleop, then save the map from the workstation.
6. `navigation.launch.py` (Nav2: NavFn/Theta*, DWB/RPP, collision monitor, velocity smoother)
7. `ugv02_audio`: ReSpeaker DOA/VAD and `/tts/say`

## Networking

Each side's `cyclonedds.xml` names its own Wi-Fi interface and the other machine's IP as a unicast peer:

| File | Interface | Peer |
| --- | --- | --- |
| `ugv02/cyclonedds.xml` | `wlan0` | workstation `192.168.1.110` |
| `workstation/cyclonedds.xml` | `wlp4s0` | TX2 `192.168.1.107` |

See [Step 0](#step-0-network-and-ip-assumptions) for how to change these values and check discovery.
