# Workstation: RViz and teleop

How to watch and drive the rover from the workstation (`kaustubh@192.168.1.10`, Ubuntu 24.04, podman). ROS runs only inside the `ugv02_workstation:humble` container; the host has no ROS installed. The rover side is in [`../ugv02/README.md`](../ugv02/README.md), and the full reference is in the [root README](../README.md).

| File | What it is |
| --- | --- |
| `Dockerfile` | `ugv02_workstation:humble` image: `osrf/ros:humble-desktop` with CycloneDDS, the Nav2 RViz plugins, teleop and joy |
| `run_rviz.sh` | starts the container `ugv02_rviz`, with the DDS env and this folder mounted at `/workstation` |
| `teleop.sh` | keyboard teleop inside the running `ugv02_rviz` container |
| `cyclonedds.xml` | DDS config: binds `enp7s0` (wired, `192.168.1.10`) and peers with the TX2 at `192.168.1.107` |
| `bringup.rviz` | RViz layout for bringup: fixed frame `odom`, wheel odometry, plus scan, map and TF displays |
| `ugv02.rviz` | RViz layout for mapping and navigation later (fixed frame `map`) |

## One-time setup

```bash
cd ~/code/ros2/ugv02_ros2
git pull
podman build -t ugv02_workstation:humble workstation/    # only when the Dockerfile changes
ip -br -4 a     # enp7s0 must be 192.168.1.10, matching ugv02/cyclonedds.xml
```

If the workstation's IP or network interface changes, edit `<NetworkInterface>` in `workstation/cyclonedds.xml` and `<Peer>` in `ugv02/cyclonedds.xml`. See [Step 0](../README.md#step-0-network-and-ip-assumptions).

## Bring up

Start the rover first (see [`../ugv02/README.md`](../ugv02/README.md)). Then, at the workstation's own desktop (not over SSH, because RViz needs the screen):

**Terminal A: RViz**
```bash
cd ~/code/ros2/ugv02_ros2
./workstation/run_rviz.sh -d /workstation/bringup.rviz
```

The orange arrows show `/odom/wheel`. To see the lidar, set **Global Options → Fixed Frame** to `laser_frame`. There is no URDF or TF yet, so RViz shows either the scan or the odometry, not both together.

**Terminal B: teleop.** Start it after RViz, because it joins RViz's container.
```bash
cd ~/code/ros2/ugv02_ros2
./workstation/teleop.sh                      # starts at 0.15 m/s, 0.8 rad/s
SPEED=0.25 TURN=1.0 ./workstation/teleop.sh  # different start speeds
```

Keep the teleop terminal focused while driving:

| Key | Action |
| --- | --- |
| `i` / `,` | forward / backward |
| `j` / `l` | spin left / right in place |
| `u` `o` `m` `.` | curves |
| `k` or space | stop |
| `q` / `z` | all speeds up / down 10 % |
| `w` / `x` | forward speed only up / down |
| `e` / `c` | turn speed only up / down |

- The rover caps speed at 0.4 m/s and 2.0 rad/s.
- Releasing the keys stops it within about 1 s.
- Below about 0.1 m/s the motors can run unevenly, so press `q` a few times if driving feels jerky.

**Terminal C (optional): inspect**
```bash
podman exec -it ugv02_rviz bash
ros2 node list                       # /ugv02_driver /ugv02_power /rplidar_node
ros2 topic hz /scan                  # ~7 Hz
ros2 topic hz /odom/wheel            # ~20 Hz
ros2 topic echo /battery_voltage     # UGV02 pack
ros2 topic echo /tx2/battery         # TX2 supply
ros2 topic echo /diagnostics         # TX2 rails and temperatures (level 0 OK, 1 WARN, 2 ERROR)
```

To run a different command in a new container instead of a shell: `./workstation/run_rviz.sh <command>`, for example `./workstation/run_rviz.sh ros2 topic list`.

## Shut down

1. Ctrl-C in teleop. It sends a final stop.
2. Close RViz, or press Ctrl-C in terminal A. This removes the `ugv02_rviz` container.
3. Stop the rover on the TX2: `docker stop ugv02_ros2`.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `ros2 node list` is empty | Check that the rover is running. Check the IPs: TX2 `192.168.1.107` on `wlan0`, workstation `192.168.1.10` on `enp7s0`. Both `cyclonedds.xml` files must name each other. Then restart both containers. |
| `teleop.sh`: no such container | Start `run_rviz.sh` first. |
| `the container name "ugv02_rviz" is already in use` | An old container is left over: `podman rm -f ugv02_rviz`. |
| `exec: -d: invalid option` | An old `run_rviz.sh`: `git pull`, or put `rviz2` before `-d`. |
| `libGL error ... nouveau` at start | Harmless. RViz falls back to software rendering (OpenGL 4.5). |
| `Message Filter dropping message: frame 'laser_frame'` | The fixed frame is `odom` and there's no TF yet. Switch Fixed Frame to `laser_frame` to see the scan. |
| teleop exits with a parameter type error | SPEED and TURN must be numbers. `teleop.sh` already turns `1` into `1.000`. |
