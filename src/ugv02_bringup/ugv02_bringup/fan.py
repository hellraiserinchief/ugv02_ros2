"""Temperature -> fan duty for the 12 V fan on the rover board's IO4/IO5 output.

Pure Python (no ROS imports), Python 3.6 compatible, so it can be unit-tested
anywhere. The ugv02_fan node feeds it temperatures and publishes what
update() returns; the driver turns that into {"T":132,...}.

The output is the supply PWM of a 2-wire fan (a MOSFET chops its ground at
200 Hz), not a 4-pin fan's 25 kHz control line. That shapes the curve:

  * below min_duty a 2-wire fan stalls or will not start, so the duty is
    either 0 or at least min_duty;
  * starting from standstill needs more than min_duty, so every start is a
    short kick at kick_duty;
  * hysteresis: the temperature the curve uses follows a rise at once, but
    only follows a fall once it is more than `hysteresis` degrees below it.
    Sensor jitter (+-0.5 C) then cannot make the fan hunt or click on/off;
  * fail-safe: no temperature for stale_s -> failsafe_duty (full by default).
"""

import math


def _clamp01(value):
    return max(0.0, min(1.0, float(value)))


class FanCurve(object):

    def __init__(self, temp_on=50.0, temp_full=70.0, min_duty=0.4, hysteresis=4.0,
                 kick_duty=1.0, kick_s=2.0, stale_s=5.0, failsafe_duty=1.0):
        if not temp_full > temp_on:
            raise ValueError('temp_full must be above temp_on')
        if not 0.0 < min_duty <= 1.0:
            raise ValueError('min_duty must be in (0, 1]')
        if hysteresis < 0 or kick_s < 0 or stale_s <= 0:
            raise ValueError('hysteresis and kick_s must be >= 0, stale_s > 0')
        self.temp_on = float(temp_on)
        self.temp_full = float(temp_full)
        self.min_duty = float(min_duty)
        self.hysteresis = float(hysteresis)
        self.kick_duty = _clamp01(kick_duty)
        self.kick_s = float(kick_s)
        self.stale_s = float(stale_s)
        self.failsafe_duty = _clamp01(failsafe_duty)

        self.t_eff = None        # temperature the curve uses (after hysteresis)
        self.temp_at = None      # when the last temperature arrived
        self.started = None      # first update() call: start of the no-data grace
        self.want = 0.0          # last duty asked for, before the kick
        self.kick_until = None
        self.reason = 'waiting'  # waiting | auto | manual | stale | kick (for logs/screens)

    def on_temperature(self, celsius, now):
        """Feed one temperature reading (deg C). Non-finite values are ignored."""
        if celsius is None or not math.isfinite(celsius):
            return
        if self.t_eff is None or celsius > self.t_eff:
            self.t_eff = celsius
        elif celsius < self.t_eff - self.hysteresis:
            self.t_eff = celsius + self.hysteresis
        self.temp_at = now

    def curve(self, celsius):
        """The duty for a temperature: 0 below temp_on, min_duty..1 up to temp_full."""
        if celsius < self.temp_on:
            return 0.0
        if celsius >= self.temp_full:
            return 1.0
        frac = (celsius - self.temp_on) / (self.temp_full - self.temp_on)
        return self.min_duty + (1.0 - self.min_duty) * frac

    def update(self, now, manual=None):
        """Duty (0..1) to send now, or None while waiting for the first reading.

        manual: a duty that overrides the curve (still floored and kick-started).
        """
        if self.started is None:
            self.started = now
        if manual is not None:
            want, reason = _clamp01(manual), 'manual'
        elif self.temp_at is None:
            if now - self.started < self.stale_s:
                self.reason = 'waiting'
                return None
            want, reason = self.failsafe_duty, 'stale'
        elif now - self.temp_at > self.stale_s:
            want, reason = self.failsafe_duty, 'stale'
        else:
            want, reason = self.curve(self.t_eff), 'auto'

        if 0.0 < want < self.min_duty:
            want = self.min_duty
        if self.want == 0.0 and want > 0.0 and want < self.kick_duty and self.kick_s > 0:
            self.kick_until = now + self.kick_s
        self.want = want

        if self.kick_until is not None and now < self.kick_until and want > 0.0:
            self.reason = 'kick'
            return max(want, self.kick_duty)
        self.kick_until = None
        self.reason = reason
        return want
