# Rover side: Jetson TX2

How to bring up the rover's software on the TX2. The workstation side is in [`../workstation/README.md`](../workstation/README.md), and the full reference is in the [root README](../README.md).

| File | What it is |
| --- | --- |
| `Dockerfile` | `ugv02_humble:v1.0` image: ROS 2 Humble built from source for L4T r32.7.1 (headless Nav2, slam_toolbox, robot_localization, rplidar_ros, CycloneDDS, audio tools) |
| `run_rover.sh` | starts the container, builds `ugv02_bringup` from `../src`, and runs a command or a shell |
| `cyclonedds.xml` | DDS config: binds `wlan0` and peers with the workstation at `192.168.1.10` |
| `host/` | host configuration (udev device names, Docker boot fix) and its install script |
| `extra.txt` | the remaining hardware parts list |

## One-time setup

```bash
# 1. The repo must be at this path (run_rover.sh uses absolute paths)
git clone git@github.com:hellraiserinchief/ugv02_ros2.git /mnt/ssd/ugv02_ros2
cd /mnt/ssd/ugv02_ros2

# 2. Build the image (hours on the TX2; only needed when the Dockerfile changes)
docker build -t ugv02_humble:v1.0 ugv02/

# 3. Host config: device names, ModemManager ignore, Docker waits for the SSD,
#    status OLED service, rover container at boot
sudo ./ugv02/host/install_host_config.sh
```

Check the network: `ip -br -4 a` should show `wlan0` at `192.168.1.107`. The workstation must be at the `<Peer>` address in `cyclonedds.xml`. If either address changes, see [Step 0](../README.md#step-0-network-and-ip-assumptions).

## Connect the hardware

| Device | TX2 port | Device name |
| --- | --- | --- |
| UGV02 driver board (ESP32): use the board's USB port that goes to the ESP32 | micro-USB through an OTG adapter, or USB-A | `/dev/ugv_esp32` (raw `/dev/ttyACM0`) |
| RPLidar A1 | USB-A | `/dev/rplidar` (raw `/dev/ttyUSB0`) |
| ReSpeaker Mic Array v2.0, speaker on its 3.5 mm jack | USB-A | sound card `ArrayUAC10` |

The TX2 dev kit has one USB-A port, so the lidar and the ReSpeaker take turns until a USB hub is fitted. Every node tolerates its device being absent.

- Switch the UGV02 on. USB powers the ESP32 but not the motors.
- For a first test, put the rover on a stand with the **wheels off the ground**.
- Check that both devices are there with `ls -l /dev/ugv_esp32 /dev/rplidar`.

## Bring up

**At boot (default):** once the host config is installed, `ugv02-rover.service` starts the rover by itself. It waits for `wlan0` to get an address, then runs the command below. The OLED's checklist shows Rover and ROS ✓ when it's up.

```bash
systemctl status ugv02-rover          # running?
journalctl -u ugv02-rover -f          # the launch output
docker exec -it ugv02_ros2 bash       # a shell in it
sudo systemctl restart ugv02-rover    # e.g. after changing code or config
```

If the container exits with an error (e.g. a failed build), the service starts it again after 30 s. A single node dying inside the launch doesn't end the container, so check `journalctl -u ugv02-rover` or the OLED's ROS screen. `sudo systemctl disable ugv02-rover` stops it starting at boot.

**By hand:** stop the service first (`sudo systemctl stop ugv02-rover`): both use the container name `ugv02_ros2`, so a second one can't start.

```bash
cd /mnt/ssd/ugv02_ros2
./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py
```

- **Start-up:** this builds the custom packages (about 20 s), then starts the ESP32 driver, the RPLidar, the TX2 power/thermal monitor, the audio node and the OLED status feed.
- **Ready when** you see `connected to /dev/ugv_esp32` and `current scan mode: Express`.

| Variant | Command (after `./ugv02/run_rover.sh`) |
| --- | --- |
| no hardware (simulated ESP32, no lidar, no audio) | `ros2 launch ugv02_bringup rover.launch.py sim:=true` |
| without the udev rules | `ros2 launch ugv02_bringup rover.launch.py port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0` |
| no lidar | `ros2 launch ugv02_bringup rover.launch.py lidar:=false` |
| no audio node | `ros2 launch ugv02_bringup rover.launch.py audio:=false` |
| audio node only | `ros2 launch ugv02_audio audio.launch.py` |
| shell only | `./ugv02/run_rover.sh` |

## Check it works

In a second terminal, run `docker exec -it ugv02_ros2 bash`, then:

```bash
ros2 topic list
ros2 topic hz /odom/wheel           # ~20 Hz  (ESP32 wheel odometry)
ros2 topic hz /imu/data_raw         # ~20 Hz  (z ≈ 9.8-10.2 m/s² at rest)
ros2 topic echo /battery_voltage    # UGV02 pack, ~12.2 V when charged
ros2 topic hz /scan                 # ~7 Hz   (RPLidar A1, Express mode)
ros2 topic echo /tx2/battery        # TX2 supply (VDD_IN), ~19 V on the adapter
ros2 topic echo /diagnostics        # every TX2 power rail and temperature
ros2 topic echo /audio/vad          # ReSpeaker: true while someone speaks
ros2 topic pub --once /tts/say std_msgs/msg/String "{data: 'Hello from the rover'}"
```

Driving happens from the workstation (see [`../workstation/README.md`](../workstation/README.md)). For a quick test on the TX2 only, with the wheels off the ground:

```bash
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1}}"   # Ctrl-C to stop
```

The driver stops the wheels about 1 s after `/cmd_vel` goes quiet (`cmd_timeout`).

## Shut down

If the service started it, use `sudo systemctl stop ugv02-rover`. A plain `docker stop` also stops it, but if the launch exits with an error code the service treats that as a crash and starts it again 30 s later.

If you started it by hand, press Ctrl-C in the launch terminal, or from any shell:

```bash
docker stop ugv02_ros2              # ~1 s, clean (the driver sends a final stop)
```

Shutting down the TX2 (`sudo poweroff`) stops the service cleanly too.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `docker images` is empty after a reboot | Docker started before the SSD was mounted. Run `sudo systemctl restart docker`. The `host/` drop-in prevents it from happening again. |
| `cannot open /dev/ugv_esp32` | Check `ls -l /dev/ugv_esp32`. If it is missing, install the udev rules or pass `port:=/dev/ttyACM0`. A different ESP32 board has a different serial number: update the rule. |
| `cannot open` for a few seconds after plugging in | ModemManager is probing the port. The driver retries on its own; the udev rules stop it permanently. |
| no `/dev/ttyACM*` at all | Wrong port on the UGV02 board (only one goes to the ESP32), a charge-only cable, or the OTG adapter isn't seated. Check `dmesg \| tail` while plugging in. |
| lidar exits with `scan mode ... not supported` | Don't set `scan_mode`. The A1 here supports Standard, Express and Boost. |
| lidar motor keeps spinning with nothing running | The A1's motor runs whenever DTR is low. The udev rule stops it on plug-in. rplidar_node stops it on a clean shutdown, and the launch file stops it if the node exits on its own (crash, failed start). By hand, in the container: `/ros2_ws/install/ugv02_bringup/lib/ugv02_bringup/lidar_motor stop /dev/rplidar` (`start` spins it up). On the host after the install script: `sudo ugv02-lidar-motor stop /dev/rplidar`. |
| `unparsed ESP32 line` warnings | One at start-up is harmless. A steady stream means the firmware's feedback format differs: send the logged line to whoever maintains `protocol.py`. |
| wheels don't move, but the topics are fine | Check the UGV02 power switch and battery. |
| `/tts/say` is accepted but nothing is heard | Check the speaker's plug in the ReSpeaker's jack (a loose plug did this once) and the speaker's power. Test with `aplay -D plughw:ArrayUAC10,0 <file.wav>`. |
| `pyusb is not installed: no DOA/VAD` | The image predates Dockerfile step 8. Rebuild it: `docker build -t ugv02_humble:v1.0 ugv02/`. Speech still works if `espeak-ng` is present. |
| a constant hiss from the speaker | Check whether it continues with the plug pulled out. Ours does: it's the speaker's own amplifier. Keep its gain low. |
| a held teleop key stutters | `cmd_timeout` (in `src/ugv02_bringup/config/driver.yaml`) must stay above the desktop's key-repeat delay. Rebuild after editing it. |
