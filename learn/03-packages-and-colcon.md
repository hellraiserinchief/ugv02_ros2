# 3. Packages, colcon and workspaces

## The idea

ROS code is organised in **packages**. A package is a folder with a manifest (`package.xml`) that names it and lists what it depends on. Packages come in two kinds:
- **`ament_cmake`:** C++, or anything built with CMake.
- **`ament_python`:** Python, built with `setup.py`. `ugv02_bringup` is one of these.

A **workspace** is a folder with a `src/` of packages. **colcon** builds every package in it in dependency order and puts the results in `install/`.

**Sourcing** a workspace (`source install/setup.bash`) adds its `install/` to your environment, so `ros2` can find its packages, nodes, launch files and config. Workspaces stack as **overlays**:

```
/opt/ros/humble/install      ROS itself (built from source in this image)
  └─ /ros2_ws/install        rplidar_ros, slam_toolbox, nav2 ... + our ugv02_bringup
```

Source the base first, then the overlay. A package in the overlay hides the same-named package underneath.

## Where it is in this repo

`src/ugv02_bringup/`:

| File | What it does |
| --- | --- |
| `package.xml` | name, version, and the `exec_depend` list: rclpy, the message packages, `python3-serial`, `rplidar_ros`, ... |
| `setup.py` | the Python build. `entry_points` turns functions into executables: `ugv02_driver = ugv02_bringup.driver_node:main` |
| `setup.py` `data_files` | copies `launch/*.py` and `config/*.yaml` into `install/.../share/ugv02_bringup/` |
| `resource/ugv02_bringup` | an empty marker file that lets ROS find the package (the "ament index") |
| `ugv02_bringup/*.py` | the code. `protocol.py`, `ina219.py`, `tegra_power.py` and `lidar_motor.py` don't import ROS, so they can be tested alone |
| `test/` | pytest tests, run with `colcon test` |

On the TX2, `run_rover.sh` mounts the repo's `src/` at `/ros2_ws/src/custom_pkgs` and runs:

```bash
colcon build --symlink-install --packages-select ugv02_bringup
```

- **`--packages-select`:** build only our package. The rest of `/ros2_ws` was built once, inside the image.
- **`--symlink-install`:** for a Python package, colcon installs it in "develop" mode. An `.egg-link` file in `install/.../site-packages` points Python at `/ros2_ws/build/ugv02_bringup`, where `ugv02_bringup/` is a symlink back to the source. So edits to `.py` files show up without a rebuild; you still restart the node. In this image the files listed in `data_files`, the launch files and YAML configs, end up as copies, so rebuild (or restart the container) after editing those.

## Try it

Inside the container:

```bash
ros2 pkg list | grep -E "ugv02|rplidar|nav2_controller"
ros2 pkg prefix ugv02_bringup                  # /ros2_ws/install/ugv02_bringup
ros2 pkg executables ugv02_bringup             # ugv02_driver, ugv02_power, fake_esp32, lidar_motor
cat /ros2_ws/install/ugv02_bringup/lib/python3.6/site-packages/ugv02-bringup.egg-link   # the build folder
ls -l /ros2_ws/build/ugv02_bringup/ugv02_bringup                                         # ... a symlink to the source
ls -l /ros2_ws/install/ugv02_bringup/share/ugv02_bringup/*/                              # copies: rebuild after edits
cd /ros2_ws && colcon test --packages-select ugv02_bringup && colcon test-result --verbose
python3 -m pytest src/custom_pkgs/ugv02_bringup/test/test_protocol.py -k odometry -v
```

**Exercise:** add a tiny node `hello_node.py` that publishes a `std_msgs/msg/String` once a second. Add it to `entry_points`, rebuild, run it, and `ros2 topic echo` its topic. Then delete it.

## Check yourself

- Why does the TX2 image build ROS from source, while the workstation uses `apt install ros-humble-*`? (The TX2 runs Ubuntu 18.04, and Humble has no apt packages for it. The workstation container is Ubuntu 22.04, which does.)
- What does `exec_depend` change at runtime? (Nothing by itself. Tools use it: `rosdep` installs missing dependencies from it, and colcon uses it for build order and `--packages-up-to`. We added `rplidar_ros` so nobody is surprised by the launch file needing it.)
