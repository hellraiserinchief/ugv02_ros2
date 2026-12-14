# UGV02 Autonomous Mobile Robot — System Architecture & Implementation Plan

## 1. System Overview & Distributed Topology

This project implements a distributed, headless-first **ROS 2 Humble** robotics stack across three compute tiers connected over a local Wi-Fi network (`ROS_DOMAIN_ID=42`) using **Eclipse CycloneDDS** (`rmw_cyclonedds_cpp`):

1. **Rover Lower Computer (ESP32):** Hard real-time motor PID control, quadrature encoder reading, 9-axis IMU telemetry, battery monitoring, and serial JSON command parsing.
2. **Onboard Edge Compute (NVIDIA Jetson TX2):** Headless containerized ROS 2 Humble brain running hardware drivers, sensor fusion (`EKF`), 2D SLAM (`slam_toolbox`), autonomous path planning (`Nav2`), onboard voice/audio I/O (ReSpeaker + Speakers), and (in Phase 2) 3D RGB-D perception (`Kinect`).
3. **Development & Teleoperation Workstation (PC/Laptop):** GUI visualization (`RViz2`), teleoperation, map management, and remote diagnostics over CycloneDDS without burdening the TX2 with display/rendering overhead.

---

## 2. Software Architecture by Compute Node

### 2.1 Workstation (Operator & Visualization Node)
* **Role:** Off-board visualization, mission control, teleoperation, and debugging.
* **OS / Middleware:** Ubuntu 22.04 LTS (native ROS 2 Humble Desktop) or containerized ROS 2 Humble with matching `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, `ROS_DOMAIN_ID=42`, and `CYCLONEDDS_URI`.
* **Key Software & Tools:**
  * **RViz2:** Renders live `LaserScan` (`/scan`), occupancy grids (`/map`), local/global Nav2 costmaps, TF2 frames, robot URDF model, and Phase 2 Kinect point clouds (`/points` or `/depth/image_raw`) over compressed/throttled topics.
  * **Teleoperation:** `teleop_twist_keyboard` or `joy_node` publishing `/cmd_vel` during initial calibration and manual mapping runs.
  * **Map & Waypoint Management:** `nav2_map_server` CLI tools (`map_saver_cli`) to persist generated SLAM maps (`map.yaml` / `map.pgm`) and pose-graph files (`*.posegraph` / `*.data`) to disk.
  * **Diagnostics:** `rqt_graph`, `ros2 topic hz`, and `ros2 doctor` to monitor DDS discovery and Wi-Fi bandwidth utilization.

---

### 2.2 NVIDIA Jetson TX2 (Onboard Edge Brain)
* **Host OS:** JetPack 4.6.x / L4T `r32.7.1` (Ubuntu 18.04 Bionic, ARM64), with Docker storage mounted on `/mnt/ssd` to accommodate source builds, offline speech/TTS models, and map/bag logs.
* **Container Image (`ugv02_humble:v1.0`):**
  * **Base:** `dustynv/ros:humble-ros-base-l4t-r32.7.1`
  * **Compiler Toolchain:** GCC-8 / G++-8 (`CMAKE_BUILD_TYPE=Release`) for ARM64 Bionic compatibility.
  * **Middleware:** `rmw_cyclonedds_cpp` configured via `/ros2_ws/cyclonedds.xml` (`ROS_DOMAIN_ID=42`).
  * **Audio & USB Runtime Baked In:** `python3-pyaudio`, `libusb-1.0-0-dev`, `usbutils`, `alsa-utils` (`aplay`/`arecord`), and `sox` are pre-installed in the image so ReSpeaker USB control transfers (DOA/LED ring) and ALSA/PyAudio streams work out of the box when `--device /dev/snd` and `--device /dev/bus/usb` are passed to `docker run`.
  * **Headless Optimization:** All GUI/RViz packages (`rviz*`, `nav2_rviz_plugins`, `SlamToolboxPlugin`) and heavy/unsupported planners (`ompl`, `nav2_smac_planner`, `nav2_mppi_controller`) are stripped; `slam_toolbox` is compiled against `PkgConfig::TBB`.
* **Workspace Packages (`/ros2_ws` — 47 Pre-built + Custom `ugv02_bringup`):**
  1. **`ugv02_bringup` (Custom Host-Mounted Package in `/mnt/ssd/ugv02_ros2/src/`):**
     * **Serial Bridge Node (`ugv02_driver`):** Python (`pyserial`) node communicating with the ESP32 at `115200` baud; subscribes to `/cmd_vel` (`geometry_msgs/Twist`), converts linear/angular velocities to differential wheel commands (`{"T":1,"L":...,"R":...}`), and publishes `/odom/wheel` (`nav_msgs/Odometry`), `/imu/data_raw` (`sensor_msgs/Imu`), and `/battery_voltage`.
     * **Audio & Voice Node (`ugv02_audio`):** Interfaces with the ReSpeaker array (`PyAudio` + `pyusb`) to publish `/audio/raw` (`std_msgs/UInt8MultiArray` or `audio_common_msgs`), `/audio/doa` (Direction of Arrival angle in radians/degrees), and `/audio/vad` (Voice Activity Detection boolean), while subscribing to `/tts/say` (`std_msgs/String`) to play spoken status alerts and navigation cues through the onboard speakers.
     * **Robot Description (`urdf/ugv02.urdf.xacro` + `robot_state_publisher`):** Publishes static/dynamic TF transforms (`base_footprint` $\rightarrow$ `base_link` $\rightarrow$ `laser_frame`, `imu_link`, `respeaker_link`, and `camera_link`).
     * **Launch Files:** Modular launch system (`hardware.launch.py`, `slam.launch.py`, `navigation.launch.py`).
  2. **`rplidar_ros`:** Publishes 360° 2D planar scans on `/scan` (`sensor_msgs/LaserScan`).
  3. **`robot_localization` (`ekf_node`):** Fuses wheel odometry (`/odom/wheel`) and 9-axis IMU orientation/angular velocity (`/imu/data_raw`) at 30–50 Hz to publish filtered `/odometry/filtered` and the `odom` $\rightarrow$ `base_footprint` TF transform.
  4. **`slam_toolbox` (`async_slam_toolbox_node`):** Consumes `/scan` and `odom` $\rightarrow$ `base_footprint` TF to build 2D occupancy maps and publish `map` $\rightarrow$ `odom`.
  5. **`navigation2` (Nav2 Stack):** `nav2_map_server`, `nav2_amcl`, `nav2_controller` (DWB / Regulated Pure Pursuit), `nav2_planner` (NavFn / Theta*), `nav2_behaviors`, `nav2_bt_navigator`, `nav2_velocity_smoother`, `nav2_collision_monitor`, and `nav2_lifecycle_manager`.

---

### 2.3 Rover Lower Computer (Waveshare ESP32 Sub-Controller)
* **Firmware:** Waveshare UGV02 ESP32 ROS Driver (`ugv_base_ros` JSON-over-UART firmware).
* **Responsibilities:**
  * Closed-loop PID speed control across the 4 driven DC geared motors using encoder feedback.
  * High-frequency polling of the onboard 9-axis IMU (`ICM20948`) and INA219 voltage/current monitor.
  * Execution of JSON serial commands at `115200` baud (`{"T":1,"L":v_left,"R":v_right}` for velocity control; `{"T":130}` / continuous telemetry stream for chassis/IMU feedback).
  * Hardware safety watchdog: automatically halts wheel motors if serial `/cmd_vel` heartbeats time out.

---

## 3. Hardware Specifications & Wiring Setup

### 3.1 Chassis & Actuation — Waveshare UGV02
* **Drive Configuration:** 6-wheel, 4WD skid-steer off-road chassis (2 mm 5052 aluminum alloy body with shock absorption and 203 mm pitch 1020 aluminum expansion rails).
* **Dimensions & Payload:** `252 × 230 × 94 mm` footprint; `80 mm` rubber tires (`42 mm` width); `2 kg` base chassis weight; `4 kg` rated driving payload.
* **Motors & Drivers:** 4× `JGB37-520` 12V DC geared motors (5W each, quadrature encoders) driven by dual `TB6612FNG` motor driver ICs; speed range `0.05 – 0.41 m/s` (up to `1.3 m/s` unloaded), 0 m in-situ turning radius.
* **Onboard Sensors & UI:** `ICM20948` 9-axis IMU (3-axis accel, gyro, magnetometer), 0.96" OLED status display, dual 12V GPIO-switched auxiliary outputs (`ESP32-IO4` / `IO5`).
* **Power System:** 3S `18650` Li-ion battery pack (`11.1V` nominal / `12.6V` max, unprotected high-discharge cells; ~45 min continuous runtime) with onboard charging/UPS pass-through.

### 3.2 Audio & Voice I/O — Seeed ReSpeaker Mic Array + Speakers
* **Microphone Array:** Seeed Studio ReSpeaker USB Mic Array (v2.0 / 4-Mic Circular Array) with XMOS XVF-3000 DSP:
  * Hardware Acoustic Echo Cancellation (AEC) — cancels speaker playback from the microphone stream so the rover can hear wake words while speaking.
  * Beamforming, Noise Suppression, Voice Activity Detection (VAD), and 360° Direction of Arrival (DOA) estimation via USB HID control (`libusb`).
  * Programmable onboard RGB LED ring for visual state feedback (listening, thinking, navigating, low battery).
* **Speakers:** Stereo mini speakers driven either via the ReSpeaker's onboard 3.5 mm AUX audio output jack (powered amplifier module / USB-powered speakers) or a USB audio DAC connected to the TX2 USB hub.
* **Mounting Consideration:** Mount the ReSpeaker on the upper deck isolated with foam standoffs to minimize chassis motor/gearbox vibration coupling into the MEMS microphones, and keep speakers clear of the ReSpeaker PCB to maximize AEC performance.

### 3.3 Compute & Sensor Wiring Matrix
| Component | Interface & Port | Power Source | Notes |
| :--- | :--- | :--- | :--- |
| **NVIDIA Jetson TX2** | Host Compute (`--net=host`, `--privileged`) | Dedicated 12V–19V step-up/battery rail | Mounted on upper 1020 aluminum rails with `/mnt/ssd` storage |
| **UGV02 ESP32 Board** | USB-UART (`/dev/ttyUSB0` or `/dev/ttyACM0`, `115200` baud) | UGV02 3S 18650 Pack | Persistent udev symlink recommended (`/dev/ugv_esp32`) |
| **Slamtec RPLidar A1** | USB-UART CP2102 (`/dev/ttyUSB1`, `115200` baud) | Jetson TX2 USB 3.0 Hub (5V) | 360° 2D laser scanner, 12 m range; udev symlink `/dev/rplidar` |
| **ReSpeaker Mic Array** | USB 2.0 Audio + HID (`VID:PID 2886:0018`, `/dev/snd`) | Jetson TX2 USB Hub (5V) | Requires `/dev/snd` + `/dev/bus/usb` passed into Docker container |
| **Onboard Speakers** | 3.5 mm AUX from ReSpeaker (or USB Audio Out) | 5V USB / 12V Buck Rail | Enables local TTS alerts, navigation status, and voice interaction |
| **Xbox Kinect (Phase 2)** | USB 3.0 Type-A (`libfreenect` / `libfreenect2`) | Dedicated 12V regulated buck/boost supply | Requires external 12V power adapter/rail; high USB bandwidth |

---

## 4. Phased Integration & Kinect 3D Perception Roadmap

### Phase 1: Baseline 2D Autonomy & Audio Bringup (Current Milestone)
* **Active Hardware:** ESP32 Wheel Encoders + ICM20948 IMU + RPLidar A1 + ReSpeaker Mic Array + Speakers.
* **Pipeline:**
  * `EKF` odometry $\rightarrow$ `slam_toolbox` 2D mapping $\rightarrow$ `Nav2` 2D navigation.
  * ALSA / PyAudio verification (`arecord` / `aplay`), ReSpeaker DOA/VAD node, and local TTS announcements for Nav2 lifecycle/goal states ("Mapping started", "Goal reached", "Obstacle blocked").
* **Goal:** Validate reliable headless autonomous navigation, audio feedback, and baseline CPU/RAM headroom on the TX2.

### Phase 2: Kinect Hardware Bringup & Driver Selection
* **Hardware Variant Identification:**
  * **Kinect v1 (Xbox 360, Model 1414/1473):** USB 2.0 (`640×480` @ 30 Hz RGB + Depth). Uses **`libfreenect`** + ROS 2 **`kinect_ros2`** wrapper. Lower CPU/USB load on TX2.
  * **Kinect v2 (Xbox One):** USB 3.0 (`1920×1080` RGB, `512×424` ToF Depth). Uses **`libfreenect2`** (compiled with OpenGL/CUDA acceleration on TX2) + ROS 2 **`kinect2_ros2`** bridge.
* **Power & Mechanical Integration:**
  * Mount Kinect rigidly on an elevated 1020 rail mast above the RPLidar scan plane (so the mast does not occlude the 360° LiDAR sweep) and forward of the ReSpeaker array.
  * Wire Kinect 12V power input to a dedicated regulated 12V rail (never draw Kinect motor/IR power from TX2 USB ports).
  * Add static TF transform `base_link` $\rightarrow$ `camera_link` $\rightarrow$ `camera_depth_optical_frame` in `ugv02.urdf.xacro`.

### Phase 3: Nav2 3D Costmap & Point-Cloud Filtering
* **Voxel / Obstacle Layer Fusion:** Feed the Kinect depth point cloud (`/camera/depth/points`) into Nav2's `VoxelLayer` (or `depthimage_to_laserscan` for lightweight 2D projection) alongside the RPLidar `/scan` topic so the robot avoids table legs, cables, and overhanging ledges.
* **TX2 Resource Optimization:**
  * Downsample point clouds (`voxel_grid` filter at 0.03–0.05 m leaf size) and cap depth frame rate to `10–15 Hz` to preserve TX2 CPU/GPU cycles alongside audio processing.
  * Configure `cyclonedds.xml` / image transport (`compressed_image_transport`, already built in `ugv02_humble:v1.0`) so raw point clouds stay local on the TX2 while only compressed RGB/throttled previews cross Wi-Fi to the Workstation.

### Phase 4: Visual SLAM & Multimodal Voice/Vision AI (Optional Extension)
* **3D RGB-D SLAM (`rtabmap_ros`):** Combine RPLidar `/scan`, filtered `EKF` odometry, and Kinect RGB-D frames for 3D loop closure and multi-floor/textured environment mapping.
* **Multimodal Voice + Vision Commands:** Combine ReSpeaker wake-word/STT + DOA source localization (turning the UGV02 toward the speaker using `respeaker_link` TF) with TensorRT-accelerated object detection (YOLOv8/NanoDet) on the TX2's Maxwell GPU for natural-language semantic navigation (e.g., *"Go to the kitchen"* or *"Follow me"*).
