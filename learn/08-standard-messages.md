# 8. Standard messages, units and covariance

## The idea

Standard message types are a contract. If our driver fills `nav_msgs/Odometry` the standard way, then `robot_localization`, Nav2 and RViz all work with it unchanged. Every message that refers to a place or time starts with a **header**:

```
header:
  stamp: {sec, nanosec}     # when the data was measured (not when it was sent)
  frame_id: imu_link        # which frame the numbers are in (note 7)
```

**Covariance** says how much to trust each number.
- It's a matrix of variances (standard deviation squared). A 6×6 matrix is stored as a flat array of 36.
- The diagonal is `[x, y, z, roll, pitch, yaw]` for a pose, or the matching velocities for a twist.
- **Small means trusted. Huge means "I don't measure this".**
- The EKF weighs each sensor by these numbers, so they matter. Calibration later means tuning them.

## In this repo (`driver_node.py`)

**`/odom/wheel`, `nav_msgs/Odometry`:**
- `header.frame_id: odom` and `child_frame_id: base_footprint`: "the pose of base_footprint, in odom".
- `pose` is integrated from the wheel distances in `protocol.DiffDriveOdometry`. `twist` holds the current velocities.
- `pose.covariance` has the diagonal `[0.01, 0.01, 1e6, 1e6, 1e6, 0.05]`. x, y and yaw are measured. z, roll and pitch are "don't know", because a 2-D wheeled robot can't measure them.

**`/imu/data_raw`, `sensor_msgs/Imu`:**
- `angular_velocity` is the gyro in rad/s, and `linear_acceleration` is in m/s². The ESP32 sends raw counts; `protocol.py` scales them, e.g. `× 9.8/8192` for acceleration.
- `orientation_covariance[0] = -1` is the standard way to say "this message has no orientation". The ICM20948 doesn't output a fused orientation here.
- At rest, z acceleration reads about +9.8 m/s² (10.2 on ours). An accelerometer measures the push that holds it up against gravity, so it doesn't read zero.

**`/battery_voltage`, `std_msgs/Float32`:** just a number. It has no header, so no stamp or frame. That's fine for display, but a time-sensitive consumer would want a stamped type.

**`/tx2/battery`, `sensor_msgs/BatteryState`:** voltage, current (negative while discharging) and `location`, which says the source: `VDD_IN` or the INA219.

**`/diagnostics`, `diagnostic_msgs/DiagnosticArray`:**
- A list of named statuses, each with `level` OK/WARN/ERROR/STALE (0–3), a message, and key/value pairs.
- This is ROS's standard "is everything healthy?" channel. Tools like `rqt_robot_monitor` display it.

**`/scan`, `sensor_msgs/LaserScan`** (from rplidar_ros):
- `ranges[i]` is the distance at `angle_min + i × angle_increment`.
- `inf` means no return within `range_max`.
- On ours: 720 points per revolution, 0.15–12 m.

## Try it

```bash
ros2 interface show nav_msgs/msg/Odometry
ros2 topic echo --once /imu/data_raw            # check z ≈ 9.8-10.2, and covariance[0] = -1
ros2 topic echo --once /odom/wheel --field pose.pose.position
ros2 topic echo /diagnostics --field status     # levels, messages, rail values
ros2 topic echo --once /scan --field ranges | head
```

**Exercise:** tilt the rover so its nose points down. Which acceleration axis changes, and with what sign? Use that to check the IMU axes match REP 103 (x forward, y left, z up) before we write the URDF.

## Check yourself

- Why should a stamp be the measurement time rather than the publish time? (Fusion and TF look up where things were *when measured*. Wi-Fi and processing delays would otherwise smear the data.)
- Our driver stamps each message when the ESP32's line *arrives* (`self.get_clock().now()` in `driver_node.py`), because the ESP32 sends no timestamp of its own. The serial delay is a few milliseconds and roughly constant, which is good enough here. Cameras and lidars usually stamp closer to the real measurement.
