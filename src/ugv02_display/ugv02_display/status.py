"""Robot status for the OLED, gathered in ROS and written to a file (no ROS here).

The ugv02_status node feeds callbacks into StatusTracker; the tracker turns
them into a small JSON-friendly dict (rates, freshness, a smoothed battery
voltage, the last warning). write_atomic() puts it where the host service
reads it, a folder shared between the container and the host.
"""
import json
import math
import os
import time
from collections import deque

LEVELS = {30: 'W', 40: 'E', 50: 'F'}  # rcl_interfaces/Log WARN, ERROR, FATAL


class Rate(object):
    """Message rate (Hz) over a sliding window, plus last-seen time."""

    def __init__(self, window=5.0, stale=3.0):
        self.window = window
        self.stale = stale
        self.stamps = deque()
        self.last = None

    def tick(self, now):
        self.stamps.append(now)
        self.last = now
        self._trim(now)

    def _trim(self, now):
        while self.stamps and now - self.stamps[0] > self.window:
            self.stamps.popleft()

    def hz(self, now):
        self._trim(now)
        if len(self.stamps) < 2 or now - self.last > self.stale:
            return 0.0
        span = self.stamps[-1] - self.stamps[0]
        return (len(self.stamps) - 1) / span if span > 0 else 0.0

    def fresh(self, now, max_age):
        return self.last is not None and now - self.last <= max_age


class StatusTracker(object):

    def __init__(self, stale_s=3.0, battery_tau=10.0):
        self.stale_s = stale_s
        self.battery_tau = battery_tau
        self.scan = Rate()
        self.odom = Rate()
        self.battery = Rate()
        self.vad = Rate()
        self.rover_v = None
        self.tx2 = None
        self.tx2_at = None
        self.last_log = None
        self.nodes = None
        self.fan = None
        self.fan_at = None

    def on_battery(self, volts, now):
        """Rover pack voltage; exponentially smoothed so motor surges don't alarm."""
        if self.rover_v is None or self.battery.last is None:
            self.rover_v = volts
        else:
            dt = max(0.0, now - self.battery.last)
            k = min(1.0, dt / self.battery_tau)
            self.rover_v += k * (volts - self.rover_v)
        self.battery.tick(now)

    def on_tx2(self, volts, amps, source, now):
        self.tx2 = {'v': volts, 'a': abs(amps) if amps is not None else None,
                    'w': volts * abs(amps) if amps is not None else None, 'src': source}
        self.tx2_at = now

    def on_fan(self, duty, now):
        """Commanded fan duty 0..1 (/fan/duty); the fan has no speed sensor."""
        self.fan = duty if duty is not None and math.isfinite(duty) else None
        self.fan_at = now

    def on_log(self, level, node, msg, now):
        if level in LEVELS:
            self.last_log = {'level': LEVELS[level], 'node': node, 'msg': msg, 'at': now}

    def snapshot(self, now):
        esp32 = self.battery.fresh(now, self.stale_s)
        log = None
        if self.last_log:
            log = dict(self.last_log)
            log['age'] = now - log.pop('at')
        tx2_ok = self.tx2_at is not None and now - self.tx2_at <= self.stale_s
        fan_ok = self.fan_at is not None and now - self.fan_at <= self.stale_s
        return {
            'rover_v': self.rover_v if esp32 else None,
            'esp32': esp32,
            'lidar': self.scan.fresh(now, self.stale_s),
            'audio': self.vad.fresh(now, self.stale_s),
            'scan_hz': self.scan.hz(now),
            'odom_hz': self.odom.hz(now),
            'tx2': self.tx2 if tx2_ok else None,
            'nodes': self.nodes,
            'fan': self.fan if fan_ok else None,
            'last_log': log,
        }


def write_atomic(path, data):
    """Write JSON so a reader never sees a half-written file."""
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w') as f:
        json.dump(data, f)
    os.replace(tmp, path)


def read_status(path, max_age, now=None):
    """(status dict or None, age in s or None). None if missing, stale or corrupt."""
    now = time.time() if now is None else now
    try:
        age = now - os.stat(path).st_mtime
        with open(path) as f:
            data = json.load(f)
    except (OSError, IOError, ValueError):
        return None, None
    if not isinstance(data, dict):
        return None, age
    return (data if age <= max_age else None), age
