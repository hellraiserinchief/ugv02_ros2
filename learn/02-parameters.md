# 2. Parameters

## The idea

**Parameters** are named settings that belong to a node: numbers, strings, booleans and lists. They let one program run differently without code changes. For example, the same driver can run on another serial port, with different speed limits or a different track width.

- A node **declares** each parameter with a default value. Values can then come from a YAML file, from the launch file, or from the command line (`--ros-args -p name:=value`).
- Most parameters can also be read and changed at runtime with `ros2 param`. Many nodes, including ours, read them only once at startup, so a runtime change has no effect until restart.
- **Types are strict.** Declaring `cmd_timeout` as `1.0` makes it a double. Passing `1` (an integer) is then an error. That's why `workstation/teleop.sh` turns `SPEED=1` into `1.000`. Try `ros2 param set /ugv02_driver cmd_timeout 1`: it fails with "Wrong parameter type, expected 'Type.DOUBLE' got 'Type.INTEGER'".

## Where it is in this repo

The YAML file `src/ugv02_bringup/config/driver.yaml`:

```yaml
ugv02_driver:              # must match the node's name
  ros__parameters:         # fixed key (two underscores)
    port: /dev/ugv_esp32
    max_linear: 0.4
    cmd_timeout: 1.0
```

The node declares them in `driver_node.py`:

```python
p = self.declare_parameter
self.port = p('port', '/dev/ugv_esp32').value
self.cmd_timeout = p('cmd_timeout', 1.0).value
```

The launch file passes the YAML file in and can override single values. In `rover.launch.py`, `port:=` on the launch command line becomes `{'port': ...}` in the node's parameter list. A later entry overrides an earlier one.

The installed YAML is a **copy** made at build time, so edit `src/.../config/driver.yaml` and rebuild (note 3). `run_rover.sh` rebuilds on every start.

## Try it

With the rover running:

```bash
ros2 param list /ugv02_driver
ros2 param get /ugv02_driver max_linear
ros2 param describe /ugv02_driver cmd_timeout      # type (our driver declares no description text)
ros2 param dump /ugv02_driver                     # all values, as YAML
ros2 param set /ugv02_driver max_linear 0.2       # succeeds, but our driver read it at startup...
```

Does the new `max_linear` take effect while driving? It doesn't. To make it take effect, you'd add a parameter callback (`add_on_set_parameters_callback`) in the node. That's a good small exercise.

Override parameters at start-up instead. The `--ros-args -p` form works for nodes run directly. **Stop the launch first**, or two drivers will fight over one serial port:

```bash
ros2 launch ugv02_bringup rover.launch.py port:=/dev/ttyACM0     # launch argument
/ros2_ws/install/ugv02_bringup/lib/ugv02_bringup/ugv02_driver --ros-args \
    --params-file /ros2_ws/install/ugv02_bringup/share/ugv02_bringup/config/driver.yaml \
    -p port:=/dev/ttyACM0                                         # node run by hand
```

(In this image `ros2 run` hides real errors on Python 3.6, so run the installed file directly when debugging. See CLAUDE.md.)

## Check yourself

- Why is the YAML top-level key `ugv02_driver` and not the file name? (Parameters are looked up by node name. Rename the node in the launch file and the YAML stops applying.)
- `teleop_twist_keyboard` takes `speed` and `turn` parameters. Find where `teleop.sh` sets them.
