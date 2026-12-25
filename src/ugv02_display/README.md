# ugv02_display: the TX2 status OLED

A 0.96" 128×64 OLED on the TX2's J21 header. It shows the boot sequence, the network, both batteries, TX2 health, ROS status and alerts, and it keeps working when ROS or the container is down. That's what makes it useful for debugging.

## Hardware

| OLED pin | TX2 J21 |
| --- | --- |
| VCC | pin 1 (3.3 V, **not** 5 V) |
| GND | pin 6 |
| SDA | pin 3 |
| SCL | pin 5 |

- **Bus and address:** `/dev/i2c-1`, address **0x3C**. The board's silkscreen says 0x78, which is the same address in 8-bit form.
- **Controller:** the module is an **SH1106**, which shows RAM columns 2–129 of 132. Driven as an SSD1306, two columns of junk appear at one edge and the other edge is cut off.
- **Shared bus:** the INA219 (0x40) shares the same four wires.

## How it fits together

```
 TX2 host (systemd, Python 3.6)                    rover container (ROS 2)
 ┌──────────────────────────────┐                 ┌───────────────────────────┐
 │ ugv02-oled.service           │  /run/ugv02/    │ ugv02_status node         │
 │  sysinfo: IP, Wi-Fi, SSD,    │  status.json    │  /battery_voltage, /scan, │
 │  docker, VDD_IN, temps, RAM  │◀──────────────── │  /odom/wheel, /tx2/battery│
 │  alerts, screens ──▶ I2C OLED│  (shared mount) │  /audio/vad, /rosout      │
 └──────────────────────────────┘                 └───────────────────────────┘
```

- **The host service owns the display.** It starts early in boot, before Docker. Until everything is up it shows the boot checklist, then rotates through the screens every 4 s. While an alert is active, every other slot shows the alert screen; critical alerts blink.
- **The ROS node never touches the display.** Once a second it writes a small JSON file. If the file goes stale (older than 10 s) while the container is running, the display warns `ROS: no status`. The warning waits 90 s after the container appears, which covers the build and launch.

## Screens

| Screen | Shows |
| --- | --- |
| status | hostname and IP; a ✓/✗ checklist: Network, SSD, Docker, Rover (container), ROS, ESP32, Lidar, Audio; uptime |
| network | IP, Wi-Fi name, signal (dBm and bar), workstation reachable, ROS status |
| power | rover pack voltage (large, with a bar), TX2 supply V/A/W and its source (INA219 or VDD_IN), ESP32 |
| health | hottest thermal zone, load, RAM, SSD free space, uptime, container state |
| ros | node count, `/scan` and `/odom/wheel` rates, the last WARN/ERROR from `/rosout` (who, when, what) |
| alerts | rover battery low/critical, TX2 hot, TX2 supply low (if set), SSD missing, ROS silent |

## Files

| File | ROS? | Purpose |
| --- | --- | --- |
| `oled.py` | no | framebuffer (pixels, lines, boxes, bars, text in any scale) and the SH1106/SSD1306 I2C device |
| `font5x7.py` | no | the 5×7 font: ASCII plus ✓ ✗ ° … █ |
| `sysinfo.py` | no | host readers; each returns None on failure, never raises |
| `alerts.py` | no | threshold rules with hysteresis |
| `screens.py` | no | the screen layouts |
| `status.py` | no | rates, freshness and smoothed battery voltage; atomic JSON write and read |
| `service.py` | no | the host service (`ugv02-oled`) |
| `selftest.py` | no | the full display test |
| `status_node.py` | yes | `ugv02_status`, started by `rover.launch.py` (`display:=false` to skip) |

## Test the display

Run this on the TX2 host. Stop the service first, because two programs drawing at once garble the screen:

```bash
sudo systemctl stop ugv02-oled                       # if installed
cd /mnt/ssd/ugv02_ros2
PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest          # ~2 min, all tests
PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest --step   # Enter between tests
PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest --only font,screens
sudo systemctl start ugv02-oled
```

No `sudo` is needed if your user is in the `i2c` group (`nvidia` is). Each test prints what you should see:

| Test | Checks |
| --- | --- |
| pixels | all on, all off: dead or stuck pixels |
| patterns | checkerboards and 1 px stripes: even response across the panel |
| geometry | border, cross and corner labels: the column offset and orientation |
| contrast | sweep 0→255→0 |
| invert | hardware inverse |
| flip | 180° rotation (for a module mounted upside down) |
| font | every character |
| scales | text at ×1, ×2, ×3 |
| graphics | bars, boxes, pixels, inverted areas, animated |
| speed | full-frame rate (about 24 fps measured) |
| screens | every screen with sample data, including empty data, alerts and the shutdown message |
| live | every screen with this TX2's real values |
| power | display sleep and wake |

## Install the service

```bash
sudo ./ugv02/host/install_host_config.sh     # also installs ugv02-oled
journalctl -u ugv02-oled -f                  # its log
systemctl status ugv02-oled
```

The service runs a copy of `ugv02_display/*.py` from `/usr/local/lib/ugv02`, so rerun the script after changing the code. Options (flip, screen period, battery thresholds, workstation IP) are flags on `ExecStart` in `ugv02/host/ugv02-oled.service`; `python3 -m ugv02_display.service --help` lists them.

To run it by hand instead (e.g. while changing a screen): `sudo systemctl stop ugv02-oled`, then `sudo PYTHONPATH=src/ugv02_display python3 -m ugv02_display.service`. Without `sudo` it works, but VDD_IN is missing, because those sysfs files are root-only.

**Battery defaults:** the rover pack is assumed to be 3S Li-ion (12.6 V full). It warns at 10.5 V, is critical at 9.9 V, and the bar runs from 9.9 to 12.6 V. The voltage is smoothed over about 10 s, so motor surges don't trigger alerts. The TX2 supply warning is off until it runs from a battery; then set `--tx2-warn` to match `low_voltage_warn` in `power.yaml`.

## Tests

`colcon test --packages-select ugv02_display`. Or from `/ros2_ws`: `python3 -m pytest src/custom_pkgs/ugv02_display/test`. The tests use a fake I2C writer and fake sysfs files, so no display is needed.
