"""Read the Jetson TX2's on-board power monitors and thermal zones from sysfs.

The TX2 module and dev-kit carrier have INA3221 3-channel monitors on I2C
bus 0 (0x40-0x43) owned by the kernel ina3221x driver, which exposes each
rail as `rail_name_N` / `in_voltageN_input` (mV) / `in_currentN_input` (mA) /
`in_powerN_input` (mW) under an iio:device directory. These files are
root-only on the host (fine in the privileged container). Thermal zones are
`/sys/class/thermal/thermal_zone*/{type,temp}` (millidegrees C).

Pure Python, no ROS imports, Python 3.6 compatible.
"""

import glob
import os

INA3221_ROOT = '/sys/bus/i2c/drivers/ina3221x'
THERMAL_ROOT = '/sys/class/thermal'

# VDD_IN: the TX2 module's input (what tegrastats reports as module power).
# Its voltage is the supply voltage. Measured on the dev kit (19 V adapter):
# VDD_IN 19.09 V 0.24 A 4.5 W, while VDD_MUX read 19.10 V but only 0.04 A, so
# VDD_MUX is a branch, not the carrier's total input. No built-in rail gives
# the whole board's draw; the external INA219 does.
INPUT_RAIL = 'VDD_IN'


def _read_text(path):
    with open(path) as f:
        return f.read().strip()


def _read_int(path):
    return int(_read_text(path))


class Rail(object):
    __slots__ = ('name', 'device', 'channel')

    def __init__(self, name, device, channel):
        self.name = name
        self.device = device      # iio:device directory
        self.channel = channel    # 0..2

    def read(self):
        """Return (volts, amps, watts). Raises OSError/ValueError on failure."""
        base = os.path.join(self.device, '%s%d_input')
        mv = _read_int(base % ('in_voltage', self.channel))
        ma = _read_int(base % ('in_current', self.channel))
        mw = _read_int(base % ('in_power', self.channel))
        return mv / 1000.0, ma / 1000.0, mw / 1000.0


def discover_rails(root=INA3221_ROOT):
    """Find every named INA3221 channel. Unreadable or unnamed channels are skipped."""
    rails = []
    for dev in sorted(glob.glob(os.path.join(root, '*', 'iio:device*'))):
        for ch in range(3):
            try:
                name = _read_text(os.path.join(dev, 'rail_name_%d' % ch))
            except (OSError, IOError):
                continue
            if not name or name.upper() in ('NC', 'N/A', 'NONE'):
                continue
            rails.append(Rail(name, dev, ch))
    return rails


def read_rails(rails):
    """Return list of (name, volts, amps, watts) for rails that read successfully."""
    out = []
    for r in rails:
        try:
            v, a, w = r.read()
        except (OSError, IOError, ValueError):
            continue
        out.append((r.name, v, a, w))
    return out


def read_thermal(root=THERMAL_ROOT):
    """Return list of (zone_type, celsius) for readable thermal zones."""
    out = []
    for zone in sorted(glob.glob(os.path.join(root, 'thermal_zone*'))):
        try:
            name = _read_text(os.path.join(zone, 'type'))
            temp = _read_int(os.path.join(zone, 'temp')) / 1000.0
        except (OSError, IOError, ValueError):
            continue
        out.append((name, temp))
    return out


def thermal_level(readings, warn_c, error_c, ignore=()):
    """Return (level, hottest_name, hottest_c) over zones not in ignore.

    level: 0 OK, 1 WARN, 2 ERROR (matches diagnostic_msgs/DiagnosticStatus).
    """
    hottest = None
    for name, temp in readings:
        if name in ignore:
            continue
        if hottest is None or temp > hottest[1]:
            hottest = (name, temp)
    if hottest is None:
        return 0, None, None
    level = 2 if hottest[1] >= error_c else 1 if hottest[1] >= warn_c else 0
    return level, hottest[0], hottest[1]
