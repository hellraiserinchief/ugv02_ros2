# 10. Talking to hardware

ROS nodes are ordinary Linux programs, so talking to hardware is ordinary Linux. Here's what we used, from the ground up.

## USB serial devices

Both the ESP32 and the lidar connect as **USB-to-serial adapters**, and Linux turns each into a file in `/dev`:

| Device | Chip | Linux driver | Device file |
| --- | --- | --- | --- |
| UGV02 ESP32 | CH343 (`1a86:55d3`) | `cdc_acm` (standard USB serial class) | `/dev/ttyACM0` |
| RPLidar A1 | CP2102 (`10c4:ea60`) | `cp210x` | `/dev/ttyUSB0` |

The `vvvv:pppp` pairs are USB **vendor:product IDs**. `lsusb` lists them, and `dmesg` shows a device being attached when you plug it in. The `0`, `1`, ... numbers depend on plug-in order, which is why we add udev names (below).

A serial port carries bytes at an agreed **baud rate**: 115200 for both devices. The ESP32 speaks **JSON lines**: one JSON object per line, each way.

```
TX2 → ESP32   {"T":13,"X":0.1,"Z":0.0}          drive at 0.1 m/s
ESP32 → TX2   {"T":1001,"L":0,"R":0,"ax":-200,...,"odl":0,"odr":0,"v":1220}   ~20×/s
```

`protocol.py` encodes and decodes these with no ROS involved, so it can be unit-tested, and `driver_node.py` only connects it to topics. **Keep the hardware protocol separate from ROS** — it's a pattern worth copying.

## udev: stable names and device policy

**udev** is the Linux service that reacts when a device appears. Rules in `/etc/udev/rules.d/` can match a device by its attributes and then act on it. Our `ugv02/host/99-ugv02-devices.rules`:
- adds **symlinks** `/dev/ugv_esp32` and `/dev/rplidar`, matched by vendor, product and **serial number**, so the names don't depend on plug-in order;
- sets `ID_MM_DEVICE_IGNORE=1`. Otherwise ModemManager (which runs on Ubuntu) probes a new `ttyACM` port as a mobile modem. We saw it hold the ESP32 for a few seconds after every plug-in;
- clears `SYSTEMD_WANTS` for the lidar, because the `gpsd` package's own rules treat every CP2102 as a GPS receiver;
- runs `lidar_motor stop` when the lidar is plugged in.

```bash
udevadm info -a -n /dev/ttyACM0 | grep -E "idVendor|idProduct|serial"   # what rules can match on
udevadm info -q property -n /dev/ttyUSB0                                # the result after rules ran
udevadm monitor --udev            # watch events while you plug/unplug (Ctrl-C to stop)
```

## Modem control lines: DTR and the lidar motor

Besides data, a serial port has old modem **control lines**, such as DTR (Data Terminal Ready). The RPLidar A1 uses DTR as its motor switch: low means spin, high means stop.
- Linux raises DTR when a program opens the port.
- Linux drops DTR when the port is closed, if the "hang up on close" flag (`HUPCL`) is set.
- A freshly plugged-in adapter starts with DTR low, so the motor spins with nothing running.

`lidar_motor.py` opens the port, clears `HUPCL`, sets DTR with an `ioctl` call, and closes the port. That's the whole trick.

## I2C and sysfs: the power sensors

**I2C** is a two-wire bus for small chips. On the TX2:
- **Built in:** the TX2 module has INA3221 power monitors on I2C bus 0. A kernel driver already owns them and exposes readings as files in **sysfs**, e.g. `/sys/bus/i2c/drivers/ina3221x/0-0040/iio:device0/in_power0_input`. `tegra_power.py` just reads those files. (They need root, hence the privileged container.)
- **Optional extra:** the INA219 has no kernel driver here, so `ina219.py` talks to it directly through `/dev/i2c-1`. It uses `ioctl(I2C_SLAVE)` and reads and writes registers.
- **Temperatures** come from `/sys/class/thermal/thermal_zone*/temp`.

```bash
sudo i2cdetect -y -r 1                      # which addresses answer on bus 1 (J21 pins 3/5)
cat /sys/class/thermal/thermal_zone*/type   # zone names
```

## Check yourself

- Why match the ESP32 by serial number and not by USB port? (It keeps the name if you move it to another port. If you swap in a different ESP32 board, though, you must update the rule.)
- What does the ESP32 say when nobody is listening? With the driver stopped, run `python3 -m serial.tools.miniterm /dev/ugv_esp32 115200` in the container (Ctrl-] to quit). Don't use a bare `cat`: a fresh port starts at 9600 baud with echo on, so you'd see garbage and send every received byte back to the ESP32. If nothing streams, feedback is off until the driver's startup command (`T:131`) turns it on.
