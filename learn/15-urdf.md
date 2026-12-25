# 15. URDF and robot_state_publisher: telling ROS what the robot looks like

## The idea

[Note 7](07-tf-and-frames.md) ended with a gap: nobody published `base_footprint → base_link → laser_frame`, so RViz couldn't place the scans. Those links describe the robot's **body**: where each sensor is bolted on. They never change while the robot runs, and they come from one file.

- **URDF** (Unified Robot Description Format) is an XML file listing the robot's **links** (rigid parts, each with its own frame) and the **joints** between them (how a child link sits relative to its parent).
- **robot_state_publisher** reads the URDF from its `robot_description` parameter and publishes every joint as a TF transform. It also republishes the URDF on the `/robot_description` topic, so RViz can draw the robot.

## Fixed joints and /tf_static

A joint has a type:
- `fixed`: never moves (a sensor bolted to the body).
- `revolute` / `continuous`: rotates (a wheel, a pan servo).
- `prismatic`: slides.

Every joint on this rover is `fixed`. That has two consequences:
- **Published once.** robot_state_publisher sends fixed joints a single time on **`/tf_static`**, a latched topic (QoS "transient local", [note 6](06-qos.md)) that late subscribers still receive. Moving joints would go on `/tf` many times a second.
- **No joint_state_publisher.** Moving joints need a `joint_state_publisher` (or a driver) feeding `/joint_states`. Fixed ones don't, so this setup doesn't have one.

The wheels are left out on purpose. Their spin doesn't matter for navigation; the wheel odometry already describes the motion.

## Where this robot's URDF comes from

Most ROS projects write the URDF with **xacro**, XML with macros and variables. This image has no xacro package, so this repo generates the URDF in Python instead. The pipeline is the same:

```
src/ugv02_bringup/urdf/frames.yaml  ──description.py──▶  URDF string  ──▶ robot_state_publisher
(mount poses from the CAD)            (build_urdf)        (parameter)       ├─ /tf_static (every joint)
                                                                            └─ /robot_description (RViz)
```

`frames.yaml` is written by the design side: `ugv02/design/shell/frames.yaml` is a symlink to it. It holds each sensor's pose in the **deck** frame: the centre of the UGV02 top plate, on its top surface. `description.py` makes:
- **`base_footprint`:** the ground point under the deck centre. It's the frame the EKF will move.
- **`base_link`:** the deck frame itself, `deck_above_ground` (0.0839 m) above `base_footprint`.
- **One fixed joint + link per entry:** `laser_frame`, `imu_link`, `respeaker_link`, `camera_link`, the two speakers, and `kinect_link` with `kinect:=true`.
- **`camera_optical_frame`** under `camera_link`, rotated by roll −90°, yaw −90°. ROS bodies use x forward, z up; cameras use the **optical convention**, z forward (into the image), x right, y down. Image-processing nodes expect the optical frame.

**A rotation belongs in exactly one place.** The ReSpeaker board is physically turned 90°, yet `respeaker_link` has yaw 0. The audio node's `doa_offset_deg` calibration (note 12: clap straight ahead, so yaw ≈ 0) already rotates the array's angle onto the robot's forward direction. If the URDF also rotated the frame by 90°, the correction would count twice, and a clap from the front would point left in RViz. Pick one layer to own each correction.

Each joint's `<origin xyz="..." rpy="..."/>` is the child's pose in the parent: a translation in metres, then roll, pitch and yaw in radians. Those are rotations about the parent's fixed x, y and z axes, applied in that order.

## Try it

In a second shell in the running container (`docker exec -it ugv02_ros2 bash`):

```bash
cd /ros2_ws && install/ugv02_bringup/lib/ugv02_bringup/ugv02_urdf     # print the generated URDF
install/ugv02_bringup/lib/ugv02_bringup/ugv02_urdf > /tmp/u.urdf && check_urdf /tmp/u.urdf   # parse + print the tree
ros2 run tf2_ros tf2_echo base_footprint laser_frame   # Translation [-0.085, 0, 0.257]: 0.0839 + 0.173 up
ros2 topic echo --once /tf_static                      # every fixed joint, sent once
ros2 run tf2_tools view_frames                         # PDF of the tree: copy it off the TX2 to view
```

In RViz on the workstation (`bringup.rviz` now has a **RobotModel** display):
- Until the EKF exists, nothing publishes `odom → base_footprint`. Set **Fixed Frame** to `base_footprint` to see the model, or run the fake link from note 7: `ros2 run tf2_ros static_transform_publisher --frame-id odom --child-frame-id base_footprint`.
- You'll see the chassis box, the translucent shell, the lidar puck and the ReSpeaker disc. With the lidar running, the scan now lands around the model, because RViz can follow `base_footprint → laser_frame`.

Things to try:
1. **Check the IMU axes.** This is the part the EKF depends on. Watch `ros2 topic echo /imu/data_raw`:
   - At rest, `linear_acceleration.z` should be about +9.8.
   - Lift the nose and `x` should go positive.
   - Turn the rover left (counter-clockwise from above) and `angular_velocity.z` should go positive.

   If any sign is wrong, change `imu_link`'s `rpy` in `frames.yaml`.
2. **Check the lidar yaw.** Put a wall straight ahead of the rover. In RViz the scan's wall must appear at +x of `base_link`. If it's behind, set `laser_frame`'s yaw to `3.14159` (see its note in `frames.yaml`).
3. **Measure and correct.** Poses marked "measure" in `frames.yaml` are estimates. After editing the file, restart the rover (`sudo systemctl restart ugv02-rover`, or `run_rover.sh` by hand): it rebuilds the packages on start, and the installed copy is what robot_state_publisher reads.
4. **Break it.** Give `respeaker_link` the parent `nowhere`. `description.py` refuses with "frames with unknown parents", because a URDF must be a single tree with exactly one root.
