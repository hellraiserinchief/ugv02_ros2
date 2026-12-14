#!/usr/bin/env bash
docker run -it --rm \
  --name ugv02_ros2 \
  --net=host \
  --privileged \
  -v /dev:/dev \
  -v /mnt/ssd/ugv02_ros2/ugv02/cyclonedds.xml:/ros2_ws/cyclonedds.xml:ro \
  -v /mnt/ssd/ugv02_ros2/src:/ros2_ws/src/custom_pkgs \
  ugv02_humble:v1.0
