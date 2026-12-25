"""Alert rules for the status display (no ROS).

A threshold alert turns on when a value drops below (or rises above) its
limit and turns off only after it recovers past the limit plus a margin
(hysteresis), so a voltage sitting right at the limit doesn't flicker. The
rover voltage arrives already averaged by the status node, so motor surges
don't trigger alerts on their own.
"""
import time

WARN, CRIT = 1, 2


class Threshold(object):
    """Low (below=True) or high limit with hysteresis."""

    def __init__(self, limit, margin, below=True):
        self.limit = limit
        self.margin = margin
        self.below = below
        self.active = False

    def update(self, value):
        if value is None or self.limit is None:
            self.active = False
            return False
        if self.below:
            if self.active:
                self.active = value < self.limit + self.margin
            else:
                self.active = value < self.limit
        else:
            if self.active:
                self.active = value > self.limit - self.margin
            else:
                self.active = value > self.limit
        return self.active


class AlertRules(object):
    """Evaluates host + ROS status into a list of (level, short text)."""

    def __init__(self, rover_warn=10.5, rover_crit=9.9, tx2_warn=None, temp_warn=80.0,
                 temp_crit=90.0, ros_stale_s=15.0, ros_grace_s=90.0):
        self.rover_warn = Threshold(rover_warn, 0.2)
        self.rover_crit = Threshold(rover_crit, 0.2)
        self.tx2_warn = Threshold(tx2_warn, 0.3)
        self.temp_warn = Threshold(temp_warn, 3.0, below=False)
        self.temp_crit = Threshold(temp_crit, 3.0, below=False)
        self.ros_stale_s = ros_stale_s
        self.ros_grace_s = ros_grace_s   # the container builds and launches for ~20 s first
        self.container_since = None

    def evaluate(self, host, ros, ros_age):
        """host: HostInfo.collect() dict; ros: status dict or None; ros_age: s or None."""
        alerts = []
        rover_v = ros.get('rover_v') if ros else None
        crit, warn = self.rover_crit.update(rover_v), self.rover_warn.update(rover_v)
        if crit:
            alerts.append((CRIT, 'ROVER BATT %.1fV' % rover_v))
        elif warn:
            alerts.append((WARN, 'Rover batt low %.1fV' % rover_v))

        tx2 = (ros or {}).get('tx2') or {}
        tx2_v = tx2.get('v')
        if tx2_v is None and host.get('vdd_in'):
            tx2_v = host['vdd_in'][0]
        if self.tx2_warn.update(tx2_v):
            alerts.append((WARN, 'TX2 supply %.1fV' % tx2_v))

        hot = host.get('hottest')
        temp = hot[1] if hot else None
        crit, warn = self.temp_crit.update(temp), self.temp_warn.update(temp)
        if crit:
            alerts.append((CRIT, 'TX2 HOT %d°C' % temp))
        elif warn:
            alerts.append((WARN, 'TX2 warm %d°C' % temp))

        if host.get('container'):
            mono = time.monotonic()
            if self.container_since is None:
                self.container_since = mono
            if (mono - self.container_since >= self.ros_grace_s
                    and (ros_age is None or ros_age > self.ros_stale_s)):
                alerts.append((WARN, 'ROS: no status'))
        else:
            self.container_since = None
        if host.get('ssd') is False:
            alerts.append((CRIT, 'SSD not mounted'))
        alerts.sort(key=lambda a: -a[0])
        return alerts
