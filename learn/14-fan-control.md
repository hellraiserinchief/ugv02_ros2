# 14. A control loop: temperature → fan speed

## The idea

The 12 V fan in the nose should spin only as hard as the TX2's temperature needs. That is a **control loop**: measure → decide → act, over and over. Here each step is its own node, connected by topics:

```
ugv02_power ──/tx2/temperature──▶ ugv02_fan ──/fan/duty──▶ ugv02_driver ──{"T":132}──▶ ESP32 ──PWM──▶ fan
 (sensor)     sensor_msgs/          (controller)  std_msgs/      (actuator)    serial
              Temperature, 1 Hz                   Float32 0..1
```

Splitting it like this is the ROS way:
- Each node does one job and can be tested, restarted or replaced on its own.
- The topics in between are visible, so you can watch them with `ros2 topic echo`.
- You can also stand in for any stage with `ros2 topic pub`.

The driver doesn't know why the fan should spin. The fan node doesn't know about serial ports or JSON.

## The hardware: PWM through a MOSFET

The rover board's schematic (Waveshare's `ROS_Driver_for_Robots.pdf`, the "IO Control" box) shows how the fan is switched:
- Each 2-pin output has **pin 2 tied to the battery +** and **pin 1 going to an N-channel MOSFET** whose gate is ESP32 GPIO4 (IO4) or GPIO5 (IO5).
- When the MOSFET turns on, it connects the fan's − side to ground and the fan runs. This is called **low-side switching**.

The firmware drives the gate with **PWM** (pulse-width modulation) at 200 Hz:
- The output is on for a fraction of every 5 ms period. That fraction is the **duty**.
- `{"T":132,"IO4":153,"IO5":0}` means IO4 is on 153/255 = 60 % of the time.
- The fan runs at roughly that fraction of its full speed. A 2-wire 12 V fan is brushless, with its own small driver chip. Chopping its supply starves that chip for part of each period, and the rotor's inertia carries it through the gaps, so speed against duty is uneven and the 200 Hz may tick faintly.

It isn't the same as a PC's 4-pin PWM fan, and that matters for the control code:
- **Stall:** below about 40 % a 2-wire fan stalls or never starts, so `min_duty` sets a floor. The duty is either 0 or at least 40 %.
- **Kick-start:** starting from standstill needs more than 40 %, so every start is a 2 s **kick** at 100 %, then the duty drops to the curve.
- **No speed sensor:** nothing measures the fan's real speed. The OLED shows the commanded duty, not RPM.

## The controller: a curve with hysteresis

`fan.py` maps temperature to duty:

```
duty
100% ┤                     ┌──────
     │                  ╱
 40% ┤        ┌──────╱
  0% ┼────────┘
     └───────┬───────────┬──────▶ °C
            50          70
         temp_on      temp_full
```

**Hysteresis** stops the fan hunting:
- The sensor jitters by about ±0.5 °C. A plain threshold at 50 °C would switch the fan on and off every few seconds as the temperature hovers around 50.
- So the temperature the curve uses **follows rises at once, but follows falls only once they exceed 4 °C**.
- The result: the fan starts at 50 °C, keeps running down to 46 °C, and only then stops. Thermostats work the same way.

`test/test_fan.py` checks all of this without ROS. That's why the logic lives in a plain Python class and the node is a thin wrapper, as in the rest of this repo.

## Fail-safes: what happens when a piece is missing

Every link in the chain can break, and the safe direction for a fan is **on**:

| What breaks | Who notices | Result |
| --- | --- | --- |
| `ugv02_power` stops (no temperature for 5 s) | `ugv02_fan` (`stale_s`) | publishes `failsafe_duty` (100 %) and logs a warning |
| `ugv02_fan` stops (no `/fan/duty` for 5 s) | `ugv02_driver` (`fan_timeout`) | sets `fan_failsafe_duty` (100 %) |
| `ugv02_fan` never starts (no `/fan/duty` 15 s after the driver starts) | `ugv02_driver` (`fan_start_grace`) | sets 100 % |
| The driver exits (container stopped) | the driver, on the way out | sets 100 %: the TX2 keeps running and heating with no ROS |
| The ESP32 resets (it boots with the output off) | the driver resends `T:132` every 2 s (`fan_refresh`) anyway | the fan is back within 2 s. If the driver noticed the reset (feedback stopped), it also kicks the fan at full for 2 s |

This is the same pattern as the `/cmd_vel` timeout in [note 9](09-cmd-vel-and-safety.md):
- `/fan/duty` is published every second **even when it doesn't change**, so its silence means something. This is called a **heartbeat**.
- The difference is the safe state. For wheels it is stop; for a fan it is full speed.

`/fan/duty` is the controller's choice. While the driver is in its fail-safe, the OLED shows `Fan --` (no controller), not the 100 % the driver set. `fan:=false` tells the driver to leave IO4/IO5 alone completely.

## Parameters you can change while the node runs

[Note 2](02-parameters.md) covered parameters set at startup from YAML. `ugv02_fan` also reads `manual_duty` with `get_parameter()` **on every tick**, so a change takes effect within a second, without a restart:

```bash
ros2 param set /ugv02_fan manual_duty 0.6    # fixed 60 % (still floored and kick-started)
                                             # always a float: 1.0, not 1 (declared as a double)
ros2 param set /ugv02_fan manual_duty -1.0   # back to the temperature curve
ros2 param get /ugv02_fan manual_duty
```

The curve's other parameters (`temp_on`, `temp_full` and so on) are read once at startup. To change them, edit `config/fan.yaml`, rebuild and relaunch, or test a value by starting the installed executable by hand with `--ros-args -p temp_on:=45.0` (see "Try it" below).

## Try it

In a second shell in the running container (`docker exec -it ugv02_ros2 bash`):

```bash
ros2 topic echo /tx2/temperature            # the hottest TX2 zone, once a second
ros2 topic echo /fan/duty                   # what the controller decided (0.0 = off)
ros2 param set /ugv02_fan manual_duty 0.6   # listen: a 2 s burst at full, then 60 %
ros2 param set /ugv02_fan manual_duty -1.0
```

Things to try:
1. **Make the TX2 hot.** Run `stress`-like load, for example `for i in 1 2 3 4; do (while :; do :; done) & done` on the host, and watch `/tx2/temperature` and `/fan/duty` climb. Then `kill %1 %2 %3 %4`.
2. **Break the chain.** Kill the fan node with `pkill -f lib/ugv02_bringup/ugv02_fan`. After 5 s the driver logs `no /fan/duty ... fail-safe` and the fan goes to full. Then start the node again by hand with `cd /ros2_ws && install/ugv02_bringup/lib/ugv02_bringup/ugv02_fan --ros-args --params-file install/ugv02_bringup/share/ugv02_bringup/config/fan.yaml` (the installed executable, because `ros2 run` on this image's Python 3.6 hides real errors). Its first message brings the fan back to the curve.
3. **Stand in for the controller** while the fan node is stopped: `ros2 topic pub -r 1 /fan/duty std_msgs/msg/Float32 "{data: 0.5}"`. The driver can't tell the difference. With no fan node there is no kick-start, so pick a duty the fan can start at.
4. **Read the schematic.** Open the "IO Control" box in [`ROS_Driver_for_Robots.pdf`](https://files.waveshare.com/wiki/common/ROS_Driver_for_Robots.pdf) and find Q4, R54 (gate resistor) and R56 (the pull-down that keeps the fan off while the ESP32 boots).
