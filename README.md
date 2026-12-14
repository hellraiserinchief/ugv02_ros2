# ugv02_ros2

ROS 2 Humble stack for a Waveshare UGV02 rover. A Jetson TX2 on the rover runs the stack headless in a container. A desktop workstation runs RViz2 and teleop. The two talk over Wi-Fi using CycloneDDS (`ROS_DOMAIN_ID=42`).

The full design is in [PROJECT_PLAN.md](PROJECT_PLAN.md): architecture, topics, TF tree, hardware wiring and the phased roadmap. [ugv02/extra.txt](ugv02/extra.txt) lists the remaining parts still to buy for the build.

## Layout

| Path | Runs on | Contents |
| --- | --- | --- |
| `ugv02/` | Jetson TX2 (L4T r32.7.1, arm64, Docker) | Image with Humble built from source: CycloneDDS, robot_localization, slam_toolbox, Nav2 (headless), rplidar_ros and audio tools |
| `workstation/` | Operator PC (x86, podman) | RViz2, Nav2 RViz plugins, teleop and joy |
| `src/` | Mounted into the TX2 container | Custom ROS packages (planned: `ugv02_bringup`) |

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

## Networking

Each side's `cyclonedds.xml` names its own Wi-Fi interface and the other machine's IP as a unicast peer:

| File | Interface | Peer |
| --- | --- | --- |
| `ugv02/cyclonedds.xml` | `wlan0` | workstation `192.168.1.110` |
| `workstation/cyclonedds.xml` | `wlp4s0` | TX2 `192.168.1.107` |

Update both files when either IP changes. Check discovery with `ros2 node list` on both machines. `ros2 topic hz /scan` only shows data once `rplidar_ros` is running; there is no bringup launch file yet.
