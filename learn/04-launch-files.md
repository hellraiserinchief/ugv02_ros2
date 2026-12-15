# 4. Launch files

## The idea

A real robot runs many nodes, each with parameters. A **launch file** starts them all with one command, `ros2 launch <package> <file>`. In ROS 2, launch files are usually Python, and they describe *what* to start rather than doing it themselves:

| Building block | Purpose |
| --- | --- |
| `Node(package, executable, name, parameters, ...)` | start a ROS node |
| `ExecuteProcess(cmd=[...])` | start any program, such as our fake ESP32 |
| `DeclareLaunchArgument('sim', default_value='false')` | an option you pass as `sim:=true` |
| `LaunchConfiguration('sim')` | the value of that option (resolved later) |
| `OpaqueFunction(function=...)` | run Python at launch time, to make decisions with real values |
| `TimerAction(period=1.0, actions=[...])` | start something after a delay |
| `RegisterEventHandler(OnProcessExit(...))` | react when a process exits |
| `LogInfo(msg=...)` | print a message |

`ros2 launch` also handles shutdown. On Ctrl-C it sends SIGINT to every process it started and waits for them, escalating to SIGTERM and then SIGKILL if they hang.

## Where it is in this repo

`src/ugv02_bringup/launch/rover.launch.py`:

- **Arguments:** `sim`, `port`, `lidar`, `lidar_port` and `power`.
- **Choosing at launch time:** `OpaqueFunction(_setup)` reads the real values with `.perform(context)` and builds the list of actions. That's how `sim:=true` swaps the real port for the simulator's and turns the lidar off.
- **Start order:** with `sim:=true`, an `ExecuteProcess` starts `fake_esp32`. A `TimerAction` starts the driver 1 s later, so the simulator's port link exists first.
- **Lidar:** a `Node` for `rplidar_ros`, with our parameters. We don't use the package's own `rplidar_a1_launch.py`, because it sets a scan mode this lidar rejects.
- **Event handler:** `OnProcessExit(target_action=lidar_node, ...)` runs `lidar_motor stop` if the lidar node exits on its own, so a crashed driver doesn't leave the motor spinning. Launch doesn't start new processes during its own shutdown, so on Ctrl-C the hook is skipped and rplidar_node stops the motor itself.

`launch/driver.launch.py` and `launch/power.launch.py` are smaller files for starting one piece alone.

## Try it

```bash
ros2 launch ugv02_bringup rover.launch.py --show-args        # list the arguments
ros2 launch ugv02_bringup rover.launch.py sim:=true           # simulator + driver + power
ros2 launch ugv02_bringup rover.launch.py sim:=true lidar:=true lidar_port:=/tmp/nothing
#   ^ watch the lidar node die, then the lidar_motor_stop process run (and fail: no device)
ros2 launch ugv02_bringup rover.launch.py sim:=true power:=false
```

While it runs, `ros2 node list` in another shell shows exactly which nodes the arguments started.

**Exercise:** add a `rate` argument to `rover.launch.py` that is passed to `ugv02_power` as its `rate` parameter. Launch it with `rate:=2.0` and check with `ros2 topic hz /tx2/battery`. Then try `rate:=2` and read the error: an integer where the node declared a float (note 2).

## Check yourself

- Why does `_setup` call `.perform(context)` instead of using `LaunchConfiguration('sim')` directly in an `if`? (A `LaunchConfiguration` is a placeholder with no value until launch runs. Python's `if` needs a real value now.)
- Why is `docker stop` set to send SIGINT in `run_rover.sh`? (`ros2 launch` treats SIGINT like Ctrl-C and shuts its nodes down cleanly. In this image, `ros2 launch` running as PID 1 doesn't catch Docker's default SIGTERM, so Docker killed everything after 10 s. Note 11.)
