# ugv02_ros2

ROS 2 Humble stack for a Waveshare UGV02 rover. A Jetson TX2 on the rover runs the stack headless in a container. A desktop workstation runs RViz2 and teleop. The two talk over Wi-Fi using CycloneDDS (`ROS_DOMAIN_ID=42`).

The full design is in [PROJECT_PLAN.md](PROJECT_PLAN.md): architecture, topics, TF tree, hardware wiring and the phased roadmap. [ugv02/extra.txt](ugv02/extra.txt) lists the remaining parts still to buy for the build.

## Layout

Step-by-step bringup guides: [`ugv02/README.md`](ugv02/README.md) for the TX2 rover and [`workstation/README.md`](workstation/README.md) for RViz and teleop. The ROS 2 concepts behind this repo are explained in [`learn/`](learn/README.md).

| Path | Runs on | Contents |
| --- | --- | --- |
| `ugv02/` | Jetson TX2 (L4T r32.7.1, arm64, Docker) | Image with Humble built from source: CycloneDDS, robot_localization, slam_toolbox, Nav2 (headless), rplidar_ros and audio tools |
| `workstation/` | Operator PC (x86, podman) | RViz2, Nav2 RViz plugins, teleop and joy |
| `src/` | Mounted into the TX2 container | Custom ROS packages: `ugv02_bringup` (ESP32 serial driver, TX2 power monitor, launch files), `ugv02_audio` (ReSpeaker), `ugv02_display` (status OLED: host service + ROS status node, see its [README](src/ugv02_display/README.md)) |

## Rover (Jetson TX2)

```bash
docker build -t ugv02_humble:v1.0 ugv02/   # long: builds the ROS workspace from source
./ugv02/run_rover.sh                       # shell in the container (host network, privileged, /dev)
./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py            # real ESP32 + lidar
./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py sim:=true  # simulated ESP32, no lidar
docker exec -it ugv02_ros2 bash            # second shell into the running container
docker stop ugv02_ros2                     # clean stop (sends SIGINT, like Ctrl-C)
```

On every start `run_rover.sh` builds the custom packages from `src/` (about 20 s), then runs the given command, or a shell if none. `rover.launch.py` starts the ESP32 driver, the RPLidar (`/scan`, frame `laser_frame`), the TX2 power/thermal monitor, the ReSpeaker audio node and the OLED status feed. Its arguments are:
- `sim:=true`: simulated ESP32. The lidar is then off unless `lidar:=true`.
- `port:=` / `lidar_port:=`: the serial ports. They default to `/dev/ugv_esp32` and `/dev/rplidar`.
- `lidar:=false`: don't start the lidar.
- `power:=false`: don't start the power/thermal monitor.

`run_rover.sh` uses absolute paths under `/mnt/ssd/ugv02_ros2`, so clone the repo there on the TX2. If `src/` doesn't exist yet, Docker creates it as root.

### TX2 host setup (once per TX2, needs sudo)

The host configuration is kept in `ugv02/host/`. Install it on the TX2 host, not in the container:

```bash
sudo ./ugv02/host/install_host_config.sh
ls -l /dev/ugv_esp32 /dev/rplidar          # symlinks appear once the devices are plugged in
```

It installs four things:
- **`99-ugv02-devices.rules`** into `/etc/udev/rules.d/`:
  - It gives the devices stable names: `/dev/ugv_esp32` for the UGV02 board's ESP32 (CH343, `1a86:55d3`, serial `5C37181948`, usually `ttyACM0`) and `/dev/rplidar` for the RPLidar A1 (CP2102, `10c4:ea60`, serial `0001`, usually `ttyUSB0`).
  - It tells ModemManager to leave both ports alone. Otherwise it probes the ESP32 as a modem for a few seconds after every plug-in.
  - It keeps gpsd off the lidar. gpsd's own rules register every CP2102 adapter as a GPS, and its probing would corrupt the scan data.
  - It stops the lidar motor on plug-in, using `ugv02-lidar-motor` (a copy of `src/ugv02_bringup/ugv02_bringup/lidar_motor.py` in `/usr/local/sbin`). The A1's motor otherwise spins whenever it has USB power.
  - The rules match by serial number. If you replace the ESP32 board or the lidar, update the serial in the rule. `udevadm info -a -n /dev/ttyACM0 | grep serial` shows it.
- **`docker-wait-for-ssd.conf`** into `/etc/systemd/system/docker.service.d/`. Docker's storage is on the SSD, and without this Docker can start before the SSD is mounted. All images then seem to be missing until Docker is restarted.
- **`ugv02-oled.service`** into `/etc/systemd/system/`, with a copy of `src/ugv02_display/ugv02_display/` in `/usr/local/lib/ugv02`. It runs the TX2 status OLED (SH1106 at 0x3C on J21, `/dev/i2c-1`) from boot to shutdown: boot checklist, IP and Wi-Fi, both batteries, temperatures, the last ROS warning, and alerts. ROS data comes from `/run/ugv02/status.json`, which the `ugv02_status` node writes; `run_rover.sh` mounts that folder. Rerun the script after changing the display code. Details and the display self-test: [`src/ugv02_display/README.md`](src/ugv02_display/README.md).
- **`ugv02-rover.service`** into `/etc/systemd/system/`, enabled but not started by the script. At every boot it waits for `wlan0` to get an address, then runs `run_rover.sh ros2 launch ugv02_bringup rover.launch.py`, and starts it again 30 s after the container exits with an error, e.g. a failed build. A single node dying inside the launch doesn't end the container, so that isn't restarted. Stop it (`sudo systemctl stop ugv02-rover`) before running `run_rover.sh` by hand, because both use the container name `ugv02_ros2`. Its log: `journalctl -u ugv02-rover -f`.

To undo: `sudo systemctl disable --now ugv02-oled ugv02-rover`, then `sudo rm -r /etc/systemd/system/ugv02-rover.service /etc/udev/rules.d/99-ugv02-devices.rules /usr/local/sbin/ugv02-lidar-motor /etc/systemd/system/docker.service.d/wait-for-ssd.conf /etc/systemd/system/ugv02-oled.service /usr/local/lib/ugv02`, then `sudo udevadm control --reload-rules && sudo systemctl daemon-reload`.

USB ports on the TX2 dev kit:
- The UGV02 board has two USB ports. Only one of them goes to the ESP32: the other showed nothing on the TX2.
- Both TX2 ports work. The micro-USB OTG port needs an OTG adapter (micro-B male to USB-A female), which switches it to host mode.
- Tested layout: ESP32 on the OTG port, lidar on the USB-A port.

Inside the container, `run_rover.sh` sets the DDS environment (`RMW_IMPLEMENTATION`, `ROS_DOMAIN_ID=42`, `CYCLONEDDS_URI`) with `-e`, and `~/.bashrc` sets it again for interactive shells. `src/` is mounted at `/ros2_ws/src/custom_pkgs`:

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

`run_rviz.sh` mounts the `workstation/` folder it sits in at `/workstation`, so it works from any clone of this repo. Any arguments are run instead of a shell, e.g. `./workstation/run_rviz.sh rviz2 -d /workstation/bringup.rviz`. If the first argument is an option, `rviz2` is put in front, so `./workstation/run_rviz.sh -d /workstation/bringup.rviz` does the same.

## Bringup and testing

The steps run in order. Steps 1–3 need no hardware beyond the TX2 (the external INA219 in step 3 is optional). Step 4 needs the ESP32.

### Step 0: Network and IP assumptions

The rover and the workstation find each other by unicast peer IP, so these values must match your network:

| Setting | Current value | Where it is set |
| --- | --- | --- |
| TX2 Wi-Fi IP / interface | `192.168.1.107` on `wlan0` | IP: `workstation/cyclonedds.xml` (`<Peer>`). Interface: `ugv02/cyclonedds.xml` (`<NetworkInterface>`) |
| Workstation IP / interface | `192.168.1.10` on `enp7s0` (wired Ethernet; its Wi-Fi `wlp4s0` is .51 and unused for DDS) | IP: `ugv02/cyclonedds.xml` (`<Peer>`). Interface: `workstation/cyclonedds.xml` (`<NetworkInterface>`) |
| Subnet | both on the same `192.168.1.0/24` LAN (TX2 on Wi-Fi, workstation wired) | your router |
| DDS domain | `ROS_DOMAIN_ID=42`, `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` | `ugv02/run_rover.sh` and `workstation/run_rviz.sh` (`-e`), and both Dockerfiles (`.bashrc`) |

To change them:

1. On each machine, run `ip -br -4 a` and note the Wi-Fi interface name and IPv4 address.
2. In `ugv02/cyclonedds.xml`, set `<NetworkInterface name=...>` to the TX2 interface and `<Peer address=...>` to the **workstation** IP.
3. In `workstation/cyclonedds.xml`, set `<NetworkInterface name=...>` to the workstation interface and `<Peer address=...>` to the **TX2** IP.
4. Restart both containers. No image rebuild is needed: `run_rover.sh` bind-mounts `ugv02/cyclonedds.xml` over the copy in the image, and `run_rviz.sh` mounts the workstation folder.
5. Give both machines DHCP reservations on the router, so the IPs don't change between boots.

To check: start any node on one side (for example `ros2 run demo_nodes_cpp talker`) and run `ros2 node list` on the other. `ros2 doctor --report` shows the active RMW and network settings. Keep the `127.0.0.1` peer; local nodes need it.

### Step 1: Build and unit-test `ugv02_bringup` (on the TX2)

```bash
./ugv02/run_rover.sh                       # builds ugv02_bringup, opens a shell
cd /ros2_ws
colcon test --packages-select ugv02_bringup && colcon test-result --verbose
```

`run_rover.sh` uses `--rm`, so the build is lost when the container exits, and it rebuilds on every start. After editing code in a running container, rerun `colcon build --symlink-install --packages-select ugv02_bringup`. For a second shell in the running container, use `docker exec -it ugv02_ros2 bash`; its `.bashrc` sources the workspace.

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
- When you stop the publisher, the driver logs `cmd_vel timeout: stopping base` about 1 s after the last message (`cmd_timeout`), and the simulator receives `X:0.0`.
- Speeds above `max_linear` (0.4 m/s) are clamped.

### Step 2b: Drive the simulated rover from the workstation

This checks the whole software path, workstation → network → TX2 → ESP32, before any hardware is involved. First update the repo on both machines and check the IPs (step 0).

```bash
# TX2
./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py sim:=true
# workstation, terminal 1
./workstation/run_rviz.sh rviz2 -d /workstation/bringup.rviz
# workstation, terminal 2 (low default speeds; SPEED=0.3 TURN=1.0 ./workstation/teleop.sh to change)
./workstation/teleop.sh
```

What to expect:
- RViz (fixed frame `odom`) shows the Wheel Odometry arrows move as you drive.
- `ros2 topic hz /odom/wheel` in the workstation container (`podman exec -it ugv02_rviz bash`) shows about 20 Hz. The Ubuntu 24.04 host itself has no ROS.
- Releasing the keys stops the rover within about 1 s (`cmd_timeout`). It is 1.0 s rather than 0.5 s because the desktop's key-repeat delay (about 0.5–0.66 s) made held keys stutter at 0.5 s.

### Step 3: TX2 power and thermal monitor

`ugv02_power` needs no extra hardware. It reads the TX2's own INA3221 power monitors and thermal zones from sysfs. These files are root-only, so run it in the privileged container. If an external INA219 is fitted, it uses that too.

```bash
ros2 launch ugv02_bringup power.launch.py
ros2 topic echo /tx2/battery        # supply voltage (V), current (A, negative = discharging)
ros2 topic echo /tx2/power_in       # TX2 module input power (W, VDD_IN)
ros2 topic echo /tx2/temperature    # hottest thermal zone (C), feeds the fan control
ros2 topic echo /diagnostics        # every rail (V, A, W) and every thermal zone
```

On the workstation, `ros2 topic echo /diagnostics` shows the statuses: level 0 is OK, 1 WARN and 2 ERROR. A GUI viewer (`ros-humble-rqt-robot-monitor`) isn't in the workstation image yet.

What the outputs mean:
- The **rails** are the module rails (`VDD_IN`, `VDD_SYS_CPU`, `VDD_SYS_GPU`, `VDD_SYS_SOC`, `VDD_SYS_DDR`, `VDD_4V0_WIFI`) and the dev-kit carrier rails (`VDD_MUX`, `VDD_5V0_IO_SYS`, `VDD_3V3_SYS`, and others).
- **`/tx2/battery`** comes from the external INA219 if one is fitted, which measures the whole TX2 board. Otherwise it uses `VDD_IN`: its voltage is the supply voltage, but its current covers only the module, not the carrier's USB devices and fan. `VDD_MUX` is not the carrier's total input (on the dev kit it read 0.04 A against `VDD_IN`'s 0.24 A). The message's `location` field names the source.
- **Measured on the dev kit** (19 V adapter, idle): `VDD_IN` 19.09 V, 0.24 A, 4.5 W.
- **Clean shutdown:** below `shutdown_voltage` (12.0 V, smoothed) for `shutdown_delay` (30 s), the node writes `/run/ugv02/shutdown.json`. The host's `ugv02-oled` service shows `LOW BATT ... off in 15s` and runs `systemctl poweroff`. If the voltage climbs back above 12.3 V first, the request is withdrawn and the countdown cancels. At power-off, the driver turns the fan off instead of leaving it at its 100 % fail-safe. On mains (19 V) it never triggers. `shutdown_voltage: 0.0` turns it off. The host half needs `sudo ./ugv02/host/install_host_config.sh` after updating. [learn/13](learn/13-host-services-and-display.md) explains the handoff.
- **Warnings:** the supply status warns below `low_voltage_warn`. The thermal status warns at `temp_warn` (80 °C) and errors at `temp_error` (90 °C) on the hottest zone. `PMIC-Die` and `thermal-fan-est` are ignored, because they are fixed or estimated values.
- **Settings** are in `config/power.yaml`. Floats must stay floats (`80.0`, not `80`), or Humble rejects the parameter.

**Optional external INA219** (not fitted yet):
- **Wiring:** put it in the TX2 supply line after the battery, with `VIN+` on the battery side and `VIN-` on the TX2 side. Power it from 3.3 V on J21 pin 1 and ground it on pin 6. Connect SDA to J21 pin 3 and SCL to J21 pin 5; these are `/dev/i2c-1`.
- **Check:** `i2cdetect -y -r 1` should show `40` (or 41/44/45 with address jumpers).
- **Startup:** the node probes for it once at startup. If it isn't found, the node logs one info line and carries on without it. Restart the node after fitting it.
- **Bus:** don't use bus 0. The kernel's `ina3221x` driver already owns addresses 0x40–0x43 there.

### Step 4: Driver on the real ESP32

1. Connect the UGV02's ESP32 USB port to the TX2 (see [TX2 host setup](#tx2-host-setup-once-per-tx2-needs-sudo)). The battery must be on and the **wheels off the ground**.
2. Check the device: `ls -l /dev/ugv_esp32`. Without the udev rules, it is the CH343 on `/dev/ttyACM0`; `dmesg | tail` shows it when plugged in.
3. Start everything: `./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py`. Without the udev rules, add `port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0`.
4. Check the feedback:
   - `ros2 topic hz /odom/wheel` should be about 20 Hz.
   - `/imu/data_raw` should show z ≈ 9.8 m/s² at rest.
   - `/battery_voltage` should match the pack voltage.
   - Measured on this rover: 20 Hz, z = 10.2 m/s², 12.2 V.
5. Drive from the workstation: run `./workstation/run_rviz.sh -d /workstation/bringup.rviz`, then `./workstation/teleop.sh` (see step 2b). Start with small speeds.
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
| `/tx2/battery` | `sensor_msgs/BatteryState` | TX2 supply: external INA219, else `VDD_IN` (`ugv02_power`) |
| `/tx2/power_in` | `std_msgs/Float32` | TX2 module input power, W (`ugv02_power`) |
| `/tx2/temperature` | `sensor_msgs/Temperature` | hottest TX2 thermal zone, °C (`ugv02_power`) |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | TX2 rails and thermal zones (`ugv02_power`) |
| `/fan/duty` | `std_msgs/Float32` | 12 V fan duty 0..1 from the TX2 temperature (`ugv02_fan`); the driver sends it as `{"T":132}` |
| `/scan` | `sensor_msgs/LaserScan` | RPLidar A1, frame `laser_frame`, about 7 Hz (`rplidar_node`) |
| `/audio/doa` | `geometry_msgs/PoseStamped` | ReSpeaker direction of arrival as a yaw in `respeaker_link`, 10 Hz (`ugv02_audio`) |
| `/audio/vad` | `std_msgs/Bool` | true while voice is detected (`ugv02_audio`) |
| `/tts/say` (sub) | `std_msgs/String` | text spoken through the ReSpeaker's 3.5 mm jack with espeak-ng (`ugv02_audio`) |

If the ESP32 stops streaming for 1 s (for example after a reboot), the driver resends the startup commands. If the serial port disappears, it reconnects.

**Fan:** the 12 V 40 mm fan plugs into the rover board's IO4 2-pin output: pin 2 is battery +, pin 1 is switched by a MOSFET. `ugv02_fan` turns `/tx2/temperature` into `/fan/duty`:
- **Curve:** off below 50 °C, 40 % at 50 °C rising to 100 % at 70 °C. It has 4 °C of hysteresis, and every start is kicked at 100 % for 2 s.
- **Sending it:** the driver sends the duty as `{"T":132,"IO4":0-255,"IO5":0}`.
- **Fail-safe:** if the temperature or `/fan/duty` stops for 5 s, `/fan/duty` never arrives within 15 s of startup, or the driver exits, the fan goes to 100 %. `T:132` is resent every 2 s, so a reset ESP32 gets its fan back. IO5 is held at 0, because one command sets both outputs.
- **Manual override:** `ros2 param set /ugv02_fan manual_duty 0.6` (`-1.0` returns to auto).
- **Settings:** `config/fan.yaml`; the channel is `fan_channel` in `config/driver.yaml`.
- **Launch:** `fan:=false` skips it, and the driver then leaves IO4/IO5 alone. [learn/14](learn/14-fan-control.md) explains it.

### Remaining roadmap

1. ~~ESP32 serial driver, TX2 power monitor, lidar bringup, udev names~~ (done and tested on hardware; `track_width` calibration still to do)
2. ~~URDF + `robot_state_publisher`~~ (done in sim; [learn/15](learn/15-urdf.md)). It's generated from `src/ugv02_bringup/urdf/frames.yaml` by `description.py`, because the image has no xacro. `rover.launch.py` starts it (`description:=false` skips it, `kinect:=true` adds `kinect_link`). Still to do: measure the marked poses (lidar scan height, IMU position) and check the IMU axes.
3. ~~Add robot_state_publisher to `rover.launch.py`~~
4. `robot_localization` EKF: `/odom/wheel` + `/imu/data_raw` → `/odometry/filtered` and `odom → base_footprint`. Take yaw rate from the gyro.
5. `slam.launch.py` (slam_toolbox async): map with teleop, then save the map from the workstation.
6. `navigation.launch.py` (Nav2: NavFn/Theta*, DWB/RPP, collision monitor, velocity smoother)
7. ~~`ugv02_audio`: ReSpeaker DOA/VAD and `/tts/say`~~ (done and tested on hardware; `/audio/raw` streaming and calibrating `doa_offset_deg` still to do)
8. ~~`ugv02_display`: TX2 status OLED~~ (display, self-test and service tested on hardware)

## Networking

Each side's `cyclonedds.xml` names its own network interface and the other machine's IP as a unicast peer:

| File | Interface | Peer |
| --- | --- | --- |
| `ugv02/cyclonedds.xml` | `wlan0` | workstation `192.168.1.10` |
| `workstation/cyclonedds.xml` | `enp7s0` | TX2 `192.168.1.107` |

See [Step 0](#step-0-network-and-ip-assumptions) for how to change these values and check discovery.
