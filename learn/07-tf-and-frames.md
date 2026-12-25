# 7. Coordinate frames and TF

## The idea

Every measurement is relative to something:
- the lidar measures distances from **its own centre**;
- the IMU measures in **its own chip's axes**;
- the wheel odometry says where the robot is relative to **where it started**.

To combine these, ROS gives every reference point a named **frame** and keeps the transforms between them in **TF**.
- TF is a tree of frames. Each link says "frame B is at this position and rotation relative to frame A, at time t".
- Any node can ask "where is the laser, in the `odom` frame, at the time of this scan?". TF chains the links to answer.

**Conventions** from REP 103 and REP 105, which everyone follows:
- **Units:** metres, radians, seconds.
- **Axes:** x forward, y left, z up. Positive rotation about z is counter-clockwise, which is a left turn.

| Frame | Meaning | Link into this frame is published by |
| --- | --- | --- |
| `map` | a fixed world frame; no drift, but it can jump when SLAM corrects itself | — (the root of the tree) |
| `odom` | a smooth world frame; never jumps, but drifts over time | `slam_toolbox` (`map → odom`) |
| `base_footprint` | the robot's centre, projected onto the ground | the EKF (`odom → base_footprint`) |
| `base_link` | the robot body | robot_state_publisher, from the URDF |
| `laser_frame`, `imu_link`, ... | each sensor's mounting position | robot_state_publisher, from the URDF |

The planned tree for this rover:

```
map → odom → base_footprint → base_link → laser_frame
                                        → imu_link
                                        → respeaker_link
```

**Each link has exactly one publisher.** That's why `driver_node.py` publishes `/odom/wheel` messages but **no TF**: the EKF will own `odom → base_footprint`. Two nodes publishing the same link makes the robot flicker between two positions.

## What you already saw

In RViz with Fixed Frame `odom`, the log filled with:

```
Message Filter dropping message: frame 'laser_frame' ... queue is full
```

Each scan is stamped `frame_id: laser_frame`. To draw it in `odom`, RViz needs the chain `odom → … → laser_frame`. Nobody publishes those links yet (no URDF, no EKF), so RViz holds scans waiting for a transform, its queue fills, and it drops them. Setting Fixed Frame to `laser_frame` avoids TF entirely, which is why the scan then appears.

## Try it

```bash
ros2 run tf2_tools view_frames            # writes frames_<date>_<time>.pdf here: copy it off the TX2 to view
ros2 run tf2_ros tf2_echo odom laser_frame   # "frame does not exist": the gap RViz hit
```

Fake the missing links to see how TF works. **Don't leave these running once the URDF and EKF exist.** (The URDF now exists, see [note 15](15-urdf.md): skip the first command, because robot_state_publisher already publishes `base_footprint → laser_frame`.)

```bash
ros2 run tf2_ros static_transform_publisher --x 0.05 --z 0.12 --frame-id base_footprint --child-frame-id laser_frame
ros2 run tf2_ros static_transform_publisher --frame-id odom --child-frame-id base_footprint
```

Now set RViz's Fixed Frame to `odom`: the scan appears, 5 cm forward and 12 cm up. The scan won't move when you drive, though, because the second fake link holds the robot still at the origin. That moving link is exactly what the EKF will provide.

(Humble's `static_transform_publisher` takes `--x/--y/--z/--roll/--pitch/--yaw`. The old positional form still works, with a warning.)

## Check yourself

- Why have both `map` and `odom`? (Nav2's controller needs smooth motion, so it uses `odom`. The planner needs global correctness, so it uses `map`. SLAM corrects drift by moving the `map → odom` link, never by making `odom` jump.)
- Which frame is the IMU's `frame_id` in our driver? (`imu_link`, set by the `imu_frame` parameter.)
