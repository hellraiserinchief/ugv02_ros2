#!/usr/bin/env bash
# Keyboard teleop into the running ugv02_rviz container (start ./run_rviz.sh first).
# Speeds start low for bench tests; i/k etc. drive, q/z scale speed, space or k stops.
# Releasing all keys stops the rover within ~0.5 s (driver cmd_timeout). teleop
# publishes once per key event, so if your desktop's key-repeat delay is longer
# than 0.5 s a held key may stutter once at the start.
SPEED=${SPEED:-0.15}   # m/s
TURN=${TURN:-0.8}      # rad/s
# The node declares these as doubles; force a decimal point so SPEED=1 works.
SPEED=$(printf '%.3f' "$SPEED")
TURN=$(printf '%.3f' "$TURN")
exec podman exec -it ugv02_rviz bash -ic \
  "ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=$SPEED -p turn:=$TURN"
