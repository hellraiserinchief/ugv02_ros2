#!/usr/bin/env bash
# Start the workstation container (RViz2, teleop, rqt) with this repo's
# workstation/ folder mounted at /workstation. Run from anywhere.
#   ./workstation/run_rviz.sh                                   interactive shell
#   ./workstation/run_rviz.sh rviz2 -d /workstation/bringup.rviz
#   ./workstation/run_rviz.sh -d /workstation/bringup.rviz      (leading option -> rviz2)
# The DDS env is passed with -e because the image sets it only in .bashrc,
# which non-interactive commands don't read.
xhost +local: > /dev/null 2>&1 || true

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"

# Arguments that start with an option are meant for rviz2.
if [ $# -gt 0 ] && [ "${1#-}" != "$1" ]; then
  set -- rviz2 "$@"
fi

podman run -it --rm \
  --name ugv02_rviz \
  --net=host \
  --security-opt label=disable \
  --device /dev/dri:/dev/dri \
  -e DISPLAY=$DISPLAY \
  -e QT_X11_NO_MITSHM=1 \
  -e XDG_RUNTIME_DIR=/tmp/runtime-root \
  -e RMW_IMPLEMENTATION=rmw_cyclonedds_cpp \
  -e ROS_DOMAIN_ID=42 \
  -e CYCLONEDDS_URI=file:///workstation/cyclonedds.xml \
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
  -v "$HERE":/workstation:Z \
  localhost/ugv02_workstation:humble "$@"
