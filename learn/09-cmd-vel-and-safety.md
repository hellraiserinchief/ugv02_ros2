# 9. Driving safely: cmd_vel and watchdogs

## The idea

Almost every ROS mobile robot is driven through one topic, **`/cmd_vel`**, of type `geometry_msgs/Twist`:
- `linear.x` is the forward speed in m/s (negative is backwards);
- `angular.z` is the turn rate in rad/s (positive turns left, counter-clockwise, per REP 103);
- a differential or skid-steer robot like the UGV02 ignores the other four fields.

Teleop, Nav2 and your own scripts all publish here, so the base driver is the single gate to the motors. That makes it the right place for safety rules:

1. **Clamp:** never pass on more than `max_linear` (0.4 m/s) or `max_angular` (2.0 rad/s).
2. **Watchdog:** if commands stop arriving, stop the motors. A crashed teleop, a dropped Wi-Fi link or a closed laptop must not leave the robot driving at its last speed.
3. **Stop on shutdown:** send a zero command when the driver exits.

The ESP32 firmware has its own heartbeat timeout as a second layer.

## Where it is in this repo

`driver_node.py`:
- `on_cmd_vel` clamps the command, sends `{"T":13,"X":v,"Z":w}` to the ESP32, and records the time.
- `watchdog` runs every 50 ms. If no `/cmd_vel` has arrived for `cmd_timeout` seconds, it sends one stop and logs `cmd_vel timeout: stopping base`.
- `shutdown` sends a stop before closing the port.

`protocol.py` has `twist_to_wheels`, the differential-drive kinematics used in `cmd_mode: wheel`:

```
v_left  = v − ω·track_width/2
v_right = v + ω·track_width/2
```

## The stutter you felt, explained

`teleop_twist_keyboard` publishes **once per key event**, not continuously. When you hold `i`:

```
t=0.00  key down → publish 0.15 m/s
        ... the desktop waits ~0.5-0.66 s before key repeat starts ...
t=0.60  repeat   → publish
t=0.63  repeat   → publish  (~30 per second from here)
```

With `cmd_timeout = 0.5`, the watchdog fired at t=0.5 in that first gap, stopping the wheels for an instant before the repeats began: a jerk. Raising `cmd_timeout` to 1.0 s fixed it. The trade-off: after a Wi-Fi drop at full speed, the rover can roll about 0.4 m before stopping. Nav2 publishes `/cmd_vel` steadily at 10–20 Hz, so with Nav2 a shorter timeout would be fine.

There's a separate, mechanical effect: at very low speeds (near the UGV02's 0.05 m/s minimum) the motors' speed control is coarse, so driving can feel uneven. A bit more speed (`q` in teleop) smooths it.

## Try it

Do this in `sim:=true`, or with the wheels off the ground.

```bash
ros2 topic echo /cmd_vel                    # watch what teleop actually sends while you press keys
ros2 topic hz /cmd_vel                      # prints nothing while idle; ~30 Hz while a key is held
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 5.0}}"
#   ^ 5 m/s requested: the driver clamps it to 0.4. In sim, fake_esp32 prints the T:13 line it got.
```

Watch the driver's log for `cmd_vel timeout: stopping base` about 1 s after each `--once`.

**Exercise:** in sim, publish `{angular: {z: 1.0}}` at 10 Hz for about 6.3 s (one full turn at 1 rad/s), then stop. Does `/odom/wheel` yaw come back to about 0? The fake ESP32 is perfect; on the real rover the same test is how `track_width` gets calibrated (root README step 4).

## Check yourself

- Why is the watchdog in the driver and not in teleop? (Teleop can be the thing that dies. The safety check must sit after every possible failure, as close to the motors as possible.)
