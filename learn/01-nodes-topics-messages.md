# 1. Nodes, topics and messages

## The idea

A ROS 2 system is a set of separate programs, called **nodes**, that exchange data. Each node does one job:

| Node | Job | Where it runs |
| --- | --- | --- |
| `/ugv02_driver` | talks to the ESP32 over USB serial | TX2 |
| `/rplidar_node` | reads the lidar | TX2 |
| `/ugv02_power` | reads the TX2's power and temperature sensors | TX2 |
| `/teleop_twist_keyboard` | turns key presses into drive commands | workstation |
| `/rviz2` | draws everything | workstation |

Nodes don't call each other directly. They communicate over **topics**: named channels such as `/cmd_vel` or `/scan`.
- A **publisher** sends messages to a topic. A **subscriber** receives every message published there.
- A topic can have any number of publishers and subscribers, and none of them know about each other.
- That's why RViz on the workstation can show `/scan` without the lidar node knowing RViz exists.

Every topic has one **message type**, which defines the fields:
- `/cmd_vel` carries `geometry_msgs/msg/Twist`: a linear velocity `{x, y, z}` and an angular velocity `{x, y, z}`.
- `/scan` carries `sensor_msgs/msg/LaserScan`: an array of distances plus the angles they were measured at.

Standard types live in packages like `std_msgs`, `geometry_msgs`, `sensor_msgs` and `nav_msgs`. Using the standard types means any ROS tool understands your data: RViz can draw it, the EKF can fuse it, and Nav2 can drive with it.

ROS 2 also has two other ways to communicate, which we haven't needed yet:
- **Services:** a request and a single reply, like a function call.
- **Actions:** long-running goals with feedback, like "drive to this point". Nav2 uses these.

## Where it is in this repo

`src/ugv02_bringup/ugv02_bringup/driver_node.py`, in `Ugv02Driver.__init__`:

```python
self.odom_pub = self.create_publisher(Odometry, 'odom/wheel', 10)
self.imu_pub = self.create_publisher(Imu, 'imu/data_raw', 10)
self.volt_pub = self.create_publisher(Float32, 'battery_voltage', 10)
self.create_subscription(Twist, 'cmd_vel', self.on_cmd_vel, 10)
self.create_timer(0.05, self.watchdog)
```

- `create_publisher(type, name, 10)`: the `10` is the queue depth, a QoS setting (note 6).
- `create_subscription(..., self.on_cmd_vel, ...)`: ROS calls `on_cmd_vel(msg)` for every message.
- `create_timer(0.05, ...)`: calls `watchdog()` every 50 ms.
- `rclpy.spin(node)` in `main()` is the loop that waits for messages and timers and runs those callbacks.
- **Topic names:** names without a leading `/` are relative. With no namespace, `odom/wheel` becomes `/odom/wheel`. If you started the node in a namespace such as `/robot1`, it would become `/robot1/odom/wheel`, which is how you'd run two robots.
- **Two kinds of logic:** the driver also runs a plain Python thread (`read_loop`) that reads serial lines and publishes. Hardware I/O sits in that thread; ROS callbacks run inside `spin`.

## Try it

Start the rover, real or `sim:=true`, then in a second shell:

```bash
ros2 node list                          # which nodes exist
ros2 node info /ugv02_driver            # its publishers, subscribers, services
ros2 topic list -t                      # every topic with its type
ros2 topic info -v /cmd_vel             # who publishes/subscribes, and their QoS
ros2 interface show geometry_msgs/msg/Twist   # the fields of a message type
ros2 topic echo /battery_voltage        # print messages as they arrive (Ctrl-C to stop)
ros2 topic echo --once /odom/wheel      # just one
ros2 topic hz /odom/wheel               # how often (~20 Hz)
ros2 topic bw /scan                     # how much bandwidth (~46 KB/s)
```

Publish from the command line. With the wheels off the ground, or in `sim:=true`:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1}}"
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 0.5}}"   # 10 Hz until Ctrl-C
```

With `--once`, the wheels turn for about 1 s and then stop. Why? See note 9.

To see the whole graph as a picture on the workstation: `podman exec -it ugv02_rviz bash -ic rqt_graph`. `bash -i` loads the ROS environment, as `teleop.sh` does.

## Check yourself

- Teleop and the driver run on different machines. What do they both need to agree on? (The topic name, the message type, the DDS domain (note 5) and compatible QoS (note 6).)
- What happens if you publish a `std_msgs/msg/String` on `/cmd_vel`? Try it. With `--once`, `ros2 topic pub` waits forever for a matching subscriber. With `-r` it publishes, but the driver never receives anything, because the types don't match.
