# 13. Outside ROS: host services, a shared folder, and the status display

## The idea

Not everything on a robot should be a ROS node. The status OLED has to work in exactly the situations where ROS doesn't: during boot before the container starts, when the container crashed, or when Wi-Fi is down and you can't SSH in. So the display is split in two:

- **A host service owns the hardware.** `ugv02-oled` is a **systemd service** on the TX2 host. systemd is Linux's service manager: it starts programs at boot, restarts them when they crash, stops them at shutdown, and keeps their logs. The service only needs the standard library, so it runs on the host's Python 3.6 without ROS.
- **A ROS node supplies the robot's data.** `ugv02_status` runs in the container with the other nodes. It subscribes to topics like any node, but its output isn't a topic: once a second it writes a JSON file.
- **A shared folder connects them.** `run_rover.sh` mounts the host's `/run/ugv02` into the container (`-v /run/ugv02:/run/ugv02`). `/run` is a RAM disk, cleared at every boot, which suits short-lived state.

This is a common pattern: **keep the robot's "black box" outside the system it watches.** If the status display were a ROS node, a ROS failure would also blank the display.

## Writing a file another program reads

The host reads the file at the same moment the node may be writing it. If the node wrote straight into `status.json`, the host could read half a file. `status.write_atomic()` avoids that:
1. It writes to `status.json.<pid>.tmp`.
2. It renames that over `status.json`.

A rename within one filesystem is **atomic**: a reader sees either the old file or the new one, never a mix.

**Freshness:** the host checks the file's modification time. A file older than 10 s means the node has stopped, so the host ignores its data and warns `ROS: no status`.

## Things the node learns from topics

| Status | How |
| --- | --- |
| ESP32 online | `/battery_voltage` arrived in the last 3 s |
| rover voltage | `/battery_voltage`, **exponentially smoothed** (each sample moves the average by dt/10 s), so a motor surge doesn't sound an alarm |
| lidar online, scan rate | `/scan` messages counted over a 5 s window |
| audio online | `/audio/vad` arrived recently |
| TX2 supply | `/tx2/battery` from `ugv02_power` |
| node count | `get_node_names()`, the same list as `ros2 node list` |
| last warning | **`/rosout`**: every node's `get_logger().warn(...)` and `.error(...)` is also published here as `rcl_interfaces/msg/Log` |

`/rosout` is worth knowing: it's how `rqt_console` shows every node's log in one place. Levels are numbers: DEBUG 10, INFO 20, WARN 30, ERROR 40, FATAL 50.

## The other direction: asking the host to power off

A container can't power off its host, and it shouldn't be able to. Yet when the TX2 pack runs low, the TX2 must shut down cleanly before a hardware cutoff (the optional LVD board, or finally the pack's BMS) pulls the power. The same shared folder solves it, this time carrying a **request** from the container to the host:

1. **The container asks.** `ugv02_power` smooths the supply voltage. When it stays below `shutdown_voltage` (12.0 V) for 30 s, the node writes `/run/ugv02/shutdown.json` (atomically, as above) and **rewrites it every second**.
2. **The host acts.** `ugv02-oled` runs as root on the host. It sees a **fresh** request and counts down 15 s on the OLED (`LOW BATT 11.9V off in 12s`). Then it touches `/run/ugv02/poweroff` and runs `systemctl poweroff`.
3. **Freshness is the cancel button.** If the voltage climbs back above 12.3 V (a charger connected to the pack), the node deletes the file. If the node stops, it deletes the file on its way out; if it crashes, the file stops being rewritten and goes stale after 5 s. Either way the host cancels (unless the countdown has already run out). The request is the same kind of **heartbeat** as `/fan/duty` and `/cmd_vel` (note 14): the host acts on a live, repeated request, never on a file that merely exists.
4. **Side effects at power-off.** systemd stops `ugv02-rover`, whose `ExecStop` touches the same marker when the system is powering off or halting (not rebooting). The driver sees the marker on exit and turns the rover-powered fan **off**, instead of its "container stopped" fail-safe of 100 %.

Two safety ideas show here:
- **Least privilege:** the container only asks; the root service decides.
- **Defence in depth:** software shutdown at 12.0 V, then the optional hardware LVD at 11.8 V, then the BMS guarding each cell (see `ugv02/design/power/README.md`).

The host side only exists once you rerun `sudo ./ugv02/host/install_host_config.sh`: the service runs an installed copy from `/usr/local/lib/ugv02`, and the rover unit gets the new `ExecStop`. Until then the request file is written but nothing acts on it.

Try it safely, with no real shutdown: stop the service (`sudo systemctl stop ugv02-oled`), then run it by hand in "display only" mode. Only one program may drive the OLED at a time; two at once give a jumbled screen, so always finish with the `pkill` line:

```bash
sudo PYTHONPATH=src/ugv02_display python3 -m ugv02_display.service --no-poweroff &
# fake a fresh request for 10 s (shorter than the 15 s countdown):
for i in $(seq 10); do echo '{"voltage": 11.9}' | sudo tee /run/ugv02/shutdown.json >/dev/null; sleep 1; done
sudo rm /run/ugv02/shutdown.json     # the countdown cancels
sudo pkill -f "ugv02_display.service --no-poweroff"   # not "sudo kill %1": sudo can't see shell job numbers
sudo systemctl start ugv02-oled
```

## Where it is in this repo

- **Host side:**
  - `ugv02/host/ugv02-oled.service`: the systemd **unit file**. It names the command, says to restart on failure, and sets when to start (`WantedBy=multi-user.target`, i.e. normal boot).
  - `ugv02/host/install_host_config.sh` copies the code to `/usr/local/lib/ugv02`, installs the unit, then runs `systemctl enable` (start at every boot) and `restart`.
- **Display code:** `src/ugv02_display/ugv02_display/`. Its README has the screen list and the wiring.
- **Alerts:** `alerts.py`. **Hysteresis**: an alert turns on below the limit and off only 0.2 V above it, so a voltage that hovers at the limit doesn't make it flicker.

## Try it

1. **Run the display self-test** (service stopped):
   `PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest --step`
2. **Install the service and watch boot:**
   - `sudo ./ugv02/host/install_host_config.sh`, then `sudo reboot`.
   - Watch the checklist fill in: Network, SSD, Docker, then Rover and ROS once you start the container.
3. **systemd commands:**
   - `systemctl status ugv02-oled` shows whether it's running, plus the last log lines.
   - `journalctl -u ugv02-oled -f` follows its log.
   - `sudo systemctl stop ugv02-oled`, then `start` again.
   - `sudo kill -9 $(pgrep -f ugv02_display.service)` kills it: watch systemd restart it after 5 s (`Restart=always`).
4. **See the shared file:**
   - Start `./ugv02/run_rover.sh ros2 launch ugv02_bringup rover.launch.py sim:=true`.
   - On the host, run `watch -n1 cat /run/ugv02/status.json`.
5. **Make a warning appear on the display.** In a container shell:
   `python3 -c "import rclpy,time; rclpy.init(); n=rclpy.create_node('me'); time.sleep(1); n.get_logger().error('hello display'); time.sleep(1)"`.
   The ros screen shows `E me` and the message. Also try `ros2 topic echo /rosout` while you do it.
6. **Watch a failure:**
   - Stop the container with `docker stop ugv02_ros2`.
   - Within about 10 s the checklist shows ✗ for Rover and ROS.
   - The power screen falls back to VDD_IN for the TX2 and shows `--` for the rover.
