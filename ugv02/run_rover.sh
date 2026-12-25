#!/usr/bin/env bash
# Start the TX2 rover container.
#
#   ./ugv02/run_rover.sh                       interactive shell
#   ./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py sim:=true
#
# On every start it builds ugv02_bringup, ugv02_audio and ugv02_display (about 20 s) from
# the mounted src/, then runs the given command, or bash if none. /run/ugv02 is
# shared with the host: ugv02_status writes the OLED's status file there.
# Second shell into a running container: docker exec -it ugv02_ros2 bash
# `docker stop ugv02_ros2` sends SIGINT (like Ctrl-C): this Humble ros2 launch
# does not handle SIGTERM, and as PID 1 it would ignore it until SIGKILL,
# skipping the driver's stop-on-shutdown. (An interactive shell as PID 1, or a
# stop during the start-up build, still falls back to SIGKILL after 10 s; no
# nodes are running then.) ROS_DOMAIN_ID is fixed at 42, matching the image's
# .bashrc, so docker exec shells always see the launched nodes.
set -e

REPO=/mnt/ssd/ugv02_ros2
TTY_FLAGS=-i
[ -t 0 ] && TTY_FLAGS=-it

exec docker run $TTY_FLAGS --rm \
  --name ugv02_ros2 \
  --stop-signal SIGINT \
  --net=host \
  --privileged \
  -v /dev:/dev \
  -v "$REPO/ugv02/cyclonedds.xml":/ros2_ws/cyclonedds.xml:ro \
  -v "$REPO/src":/ros2_ws/src/custom_pkgs \
  -v /run/ugv02:/run/ugv02 \
  -e RMW_IMPLEMENTATION=rmw_cyclonedds_cpp \
  -e ROS_DOMAIN_ID=42 \
  -e CYCLONEDDS_URI=file:///ros2_ws/cyclonedds.xml \
  -e PYTHONDONTWRITEBYTECODE=1 \
  ugv02_humble:v1.0 \
  /bin/bash -c '
    source /ros2_ws/install/setup.bash
    cd /ros2_ws
    if ! colcon build --symlink-install --packages-select ugv02_bringup ugv02_audio ugv02_display \
        > /tmp/build.log 2>&1; then
      cat /tmp/build.log; echo "ugv02 package build failed" >&2; exit 1
    fi
    source /ros2_ws/install/setup.bash
    if [ $# -gt 0 ]; then exec "$@"; else exec bash; fi
  ' run_rover "$@"
