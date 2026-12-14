#!/usr/bin/env bash
xhost +local: > /dev/null 2>&1 || true

podman run -it --rm \
  --name ugv02_rviz \
  --net=host \
  --security-opt label=disable \
  --device /dev/dri:/dev/dri \
  -e DISPLAY=$DISPLAY \
  -e QT_X11_NO_MITSHM=1 \
  -e XDG_RUNTIME_DIR=/tmp/runtime-root \
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
  -v $HOME/code/ros2/ugv02_workstation:/workstation:Z \
  localhost/ugv02_workstation:humble
