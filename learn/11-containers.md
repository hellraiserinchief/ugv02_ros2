# 11. Containers for ROS

## The idea

A **container** runs a program with its own filesystem (an **image**) but shares the host's Linux kernel. We use one on each machine:

| Machine | Tool | Image | Why |
| --- | --- | --- | --- |
| TX2 | Docker | `ugv02_humble:v1.0` | the host is Ubuntu 18.04 (JetPack 4.6), and Humble has no packages for it. The image is still 18.04, built on NVIDIA's L4T base, with Humble and our dependencies compiled from source and kept separate from the host |
| Workstation | podman | `ugv02_workstation:humble` | the host is Ubuntu 24.04, and Humble's apt packages target 22.04 |

**Images are built in layers.** Each `RUN` line in a Dockerfile is one layer, cached by its content.
- Change a line and that layer and every layer after it rebuild. Layers above it are reused.
- That's why new packages such as `pyusb` go in a **new step at the end** of `ugv02/Dockerfile`: the hours-long ROS build above it stays cached.
- **A lesson from this repo:** the Dockerfile used to `COPY cyclonedds.xml` *before* the ROS build. Changing the workstation's IP in that file invalidated every later layer, so adding two small apt packages triggered a rebuild of hours. The `COPY` now sits at the end. Put files that change often as late as possible.

## The options in our run scripts, and why

`ugv02/run_rover.sh`:

| Option | Why |
| --- | --- |
| `--net=host` | DDS needs the real network interfaces (note 5) |
| `--privileged -v /dev:/dev` | serial ports, I2C, sound and USB devices, and root-only sysfs power files. Devices that appear later (like a replugged ESP32) are visible too |
| `-v .../src:/ros2_ws/src/custom_pkgs` | a **bind mount**: our code lives on the host and is edited there; the container sees it live |
| `-v .../cyclonedds.xml:...:ro` | the DDS config, read-only |
| `-e RMW_IMPLEMENTATION=... -e ROS_DOMAIN_ID=42 ...` | environment for non-interactive commands (`~/.bashrc` only runs in interactive shells) |
| `--rm` | delete the container when it stops; the image stays |
| `--name ugv02_ros2` | so `docker exec -it ugv02_ros2 bash` can find it |
| `--stop-signal SIGINT` | see below |

The image's **entrypoint**, `/ros_entrypoint.sh`, sources ROS and then runs the given command. `run_rover.sh` adds a `bash -c` step that builds `ugv02_bringup` first.

## Signals and PID 1

`docker stop` sends a signal to the container's main process (PID 1), waits 10 s, then kills it.
- By default the signal is SIGTERM.
- In this image, `ros2 launch` running as PID 1 doesn't catch SIGTERM. Humble's launch registers a handler, but it isn't installed under this image's Python 3.6 build. Every stop took 10 s, and the nodes were killed without running their cleanup, so the driver never sent its final stop.
- `--stop-signal SIGINT` makes `docker stop` behave like pressing Ctrl-C: a clean stop in about 1 s.

```bash
grep SigCgt /proc/1/status      # inside the container: a bitmask of the signals PID 1 catches
```

## Workstation: podman and the screen

`workstation/run_rviz.sh` also passes the X11 display socket and `DISPLAY`, so RViz can open a window on the desktop.
- The `libGL error ... nouveau` lines mean the container has no driver for the GPU, so Mesa draws in software. That's fine for now.
- `teleop.sh` uses `podman exec` to run inside the RViz container, so it reuses its environment.

## Try it

```bash
docker images                     # TX2: images and sizes
docker history --no-trunc ugv02_humble:v1.0 | head   # layers, newest first: find the alsa-utils/sox one
docker ps                         # running containers
docker exec -it ugv02_ros2 bash   # a second shell in the running rover container
podman ps                         # workstation equivalent
```

## Check yourself

- You edit `driver_node.py` on the TX2 host. What do you need to do for the change to take effect? (Restart the node. With `--symlink-install` and the bind mount, no image rebuild is needed: note 3.)
- You add an apt package. What do you need to do? (Edit the Dockerfile and rebuild the image. Put the change late in the file, so the cached layers above it are reused.)
