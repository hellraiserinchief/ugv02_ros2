"""Low-battery clean shutdown for the TX2's own pack (no ROS imports, Python 3.6).

The TX2 pack is a 4S LiFePO4 with no BMS. A hardware low-voltage cutoff
(the LVD board, ~11.8 V) is the last line of defence, but it pulls the power
like the E-stop. This module lets the software get there first: when the
smoothed supply voltage stays below shutdown_v for delay_s, ugv02_power writes
a shutdown request into /run/ugv02 (shared with the host). The host's
ugv02-oled service, which runs as root, shows a countdown and powers the TX2
off cleanly. If the voltage recovers (a charger on the pack) the request
is withdrawn and the host cancels.

    LowBattery.update(volts, now) -> 'request' | 'cancel' | None
"""

import json
import math
import os


class LowBattery(object):

    def __init__(self, shutdown_v=12.0, delay_s=30.0, recover_v=0.3, tau_s=5.0, min_valid_v=6.0):
        """shutdown_v <= 0 disables. recover_v: hysteresis above shutdown_v to withdraw.
        tau_s: smoothing of the voltage (load spikes sag it briefly).
        min_valid_v: readings below this are sensor glitches or no sensor, not a battery."""
        if delay_s < 0 or recover_v < 0 or tau_s < 0:
            raise ValueError('delay_s, recover_v and tau_s must be >= 0')
        self.shutdown_v = float(shutdown_v)
        self.delay_s = float(delay_s)
        self.recover_v = float(recover_v)
        self.tau_s = float(tau_s)
        self.min_valid_v = float(min_valid_v)
        self.volts = None        # smoothed
        self.last_t = None
        self.low_since = None
        self.bad_since = None
        self.requested = False

    @property
    def enabled(self):
        return self.shutdown_v > 0

    def update(self, volts, now):
        """Feed one supply reading. Returns 'request' when a shutdown should be
        requested, 'cancel' when an earlier request should be withdrawn, else None."""
        if not self.enabled:
            return None
        if volts is None or not math.isfinite(volts) or volts < self.min_valid_v:
            # Ignore a glitch, but don't let one every few seconds postpone the
            # shutdown forever: only 10 s of nothing but garbage restarts the hold.
            if self.bad_since is None:
                self.bad_since = now
            elif now - self.bad_since > 10.0:
                self.low_since = None
            return None
        self.bad_since = None
        if self.volts is None or self.tau_s == 0:
            self.volts = volts
        else:
            k = min(1.0, max(0.0, now - self.last_t) / self.tau_s)
            self.volts += k * (volts - self.volts)
        self.last_t = now

        if self.volts < self.shutdown_v:
            if self.low_since is None:
                self.low_since = now
            if not self.requested and now - self.low_since >= self.delay_s:
                self.requested = True
                return 'request'
        else:
            self.low_since = None
            if self.requested and self.volts >= self.shutdown_v + self.recover_v:
                self.requested = False
                return 'cancel'
        return None


def write_request(path, data):
    """Atomically write the shutdown request (the host may read it at any moment)."""
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w') as f:
        json.dump(data, f)
    os.replace(tmp, path)


def remove_request(path):
    try:
        os.remove(path)
    except OSError:
        pass
