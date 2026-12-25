"""Waveshare UGV02 ESP32 JSON-over-UART protocol helpers.

Pure Python (no ROS imports) so it can be unit-tested anywhere.
Must stay compatible with Python 3.6 (Jetson TX2 / Ubuntu 18.04 container).

Protocol (newline-terminated JSON, 115200 baud):
  host -> ESP32
    {"T":13,"X":<m/s>,"Z":<rad/s>}   ROS velocity control (firmware does kinematics)
    {"T":1,"L":<m/s>,"R":<m/s>}      per-side wheel speed control
    {"T":131,"cmd":1}                continuous feedback on
    {"T":142,"cmd":<ms>}             feedback interval
    {"T":143,"cmd":0}                command echo off
    {"T":132,"IO4":0-255,"IO5":0-255}  PWM duty of the two battery-voltage outputs
                                     (low-side MOSFETs on ESP32 GPIO4/5, 200 Hz)
  ESP32 -> host
    {"T":1001, "ax".."az", "gx".."gz", "mx".."mz", "odl", "odr", "v", ...}
"""

import collections
import json
import math

T_SPEED_CTRL = 1
T_ROS_CTRL = 13
T_FEEDBACK_FLOW = 131
T_FEEDBACK_INTERVAL = 142
T_UART_ECHO = 143
T_IO_CTRL = 132
T_BASE_FEEDBACK = 1001

# Raw-to-SI scale factors (match Waveshare ugv_ws ugv_bringup.py).
ACCEL_SCALE = 9.8 / 8192.0                 # m/s^2 per LSB (ICM20948 +-4 g)
GYRO_SCALE = math.pi / (16.4 * 180.0)      # rad/s per LSB (+-2000 dps)
MAG_SCALE = 0.15                           # uT per LSB
ODOM_SCALE = 0.01                          # cm -> m (cumulative wheel distance)
VOLTAGE_SCALE = 0.01                       # centivolts -> V

_FEEDBACK_KEYS = ('ax', 'ay', 'az', 'gx', 'gy', 'gz', 'odl', 'odr')


def _dumps(obj):
    return (json.dumps(obj, separators=(',', ':')) + '\n').encode('ascii')


def clamp(value, limit):
    """Clamp value to [-limit, limit]; NaN/inf become 0."""
    if value is None or math.isnan(value) or math.isinf(value):
        return 0.0
    return max(-limit, min(limit, float(value)))


def encode_ros_ctrl(linear, angular):
    """T:13 command: body linear (m/s) and angular (rad/s) velocity."""
    return _dumps({'T': T_ROS_CTRL, 'X': round(linear, 4), 'Z': round(angular, 4)})


def encode_wheel_speeds(left, right):
    """T:1 command: left/right side speeds in m/s."""
    return _dumps({'T': T_SPEED_CTRL, 'L': round(left, 4), 'R': round(right, 4)})


def encode_io_pwm(io4, io5):
    """T:132 command: PWM duty (0-255) of the IO4 and IO5 switched outputs."""
    def level(v):
        try:
            return max(0, min(255, int(round(float(v)))))
        except (TypeError, ValueError, OverflowError):
            return 0
    return _dumps({'T': T_IO_CTRL, 'IO4': level(io4), 'IO5': level(io5)})


def twist_to_wheels(linear, angular, track_width):
    """Differential-drive inverse kinematics: (v, w) -> (v_left, v_right)."""
    half = angular * track_width / 2.0
    return linear - half, linear + half


def scale_to_limit(wheels, limit):
    """Scale (left, right) together so neither exceeds limit (keeps the arc)."""
    left, right = wheels
    peak = max(abs(left), abs(right))
    if peak <= limit or peak == 0.0:
        return left, right
    k = limit / peak
    return left * k, right * k


def startup_commands(feedback_interval_ms):
    """Commands sent once after the port opens."""
    cmds = [
        _dumps({'T': T_UART_ECHO, 'cmd': 0}),
        _dumps({'T': T_FEEDBACK_FLOW, 'cmd': 1}),
    ]
    if feedback_interval_ms is not None and feedback_interval_ms >= 0:
        cmds.append(_dumps({'T': T_FEEDBACK_INTERVAL, 'cmd': int(feedback_interval_ms)}))
    return cmds


class Feedback(object):
    """One T:1001 sample converted to SI units."""

    __slots__ = ('accel', 'gyro', 'mag', 'odom_left', 'odom_right', 'voltage')

    def __init__(self, accel, gyro, mag, odom_left, odom_right, voltage):
        self.accel = accel            # (x, y, z) m/s^2
        self.gyro = gyro              # (x, y, z) rad/s
        self.mag = mag                # (x, y, z) uT, or None if absent
        self.odom_left = odom_left    # cumulative m
        self.odom_right = odom_right  # cumulative m
        self.voltage = voltage        # V, or None if absent


def _num(d, key):
    v = d[key]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(key)
    v = float(v)
    if math.isnan(v) or math.isinf(v):
        raise ValueError(key)
    return v


def parse_feedback(line):
    """Parse a raw serial line. Returns Feedback for valid T:1001, else None.

    Never raises on malformed input (garbage, partial lines, other T types).
    """
    if isinstance(line, bytes):
        try:
            line = line.decode('utf-8', 'replace')
        except Exception:  # pragma: no cover - 'replace' should not raise
            return None
    line = line.strip()
    if not line.startswith('{'):
        return None
    try:
        d = json.loads(line)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    try:
        if int(d.get('T', -1)) != T_BASE_FEEDBACK:
            return None
    except (TypeError, ValueError, OverflowError):
        return None
    try:
        for k in _FEEDBACK_KEYS:
            _num(d, k)
        accel = tuple(_num(d, k) * ACCEL_SCALE for k in ('ax', 'ay', 'az'))
        gyro = tuple(_num(d, k) * GYRO_SCALE for k in ('gx', 'gy', 'gz'))
        if all(k in d for k in ('mx', 'my', 'mz')):
            mag = tuple(_num(d, k) * MAG_SCALE for k in ('mx', 'my', 'mz'))
        else:
            mag = None
        voltage = _num(d, 'v') * VOLTAGE_SCALE if 'v' in d else None
        return Feedback(accel, gyro, mag,
                        _num(d, 'odl') * ODOM_SCALE,
                        _num(d, 'odr') * ODOM_SCALE,
                        voltage)
    except (KeyError, ValueError, OverflowError):
        return None


def normalize_angle(a):
    return math.atan2(math.sin(a), math.cos(a))


class DiffDriveOdometry(object):
    """Integrate cumulative left/right wheel distances into a 2D pose.

    The first sample only sets the baseline. A per-sample jump larger than
    max_step (e.g. firmware counter reset after an ESP32 reboot) re-baselines
    instead of teleporting the pose.

    Velocities are differenced over at least vel_window seconds: odometer
    counts are coarse (1 cm), so per-sample differences at 20 Hz are noisy.
    """

    def __init__(self, track_width, max_step=0.5, vel_window=0.25):
        if track_width <= 0:
            raise ValueError('track_width must be > 0')
        self.track_width = float(track_width)
        self.max_step = float(max_step)
        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0
        self.v = 0.0
        self.w = 0.0
        self.vel_window = float(vel_window)
        self._last = None   # (left, right, t)
        self._dist = 0.0    # cumulative path length along heading
        self._turn = 0.0    # cumulative unwrapped yaw
        self._hist = collections.deque()   # (t, dist, turn)
        self.resets = 0

    def update(self, left, right, t):
        """Feed cumulative distances (m) at time t (s). Returns True if pose advanced."""
        if self._last is None:
            self._last = (left, right, t)
            self._hist.append((t, self._dist, self._turn))
            return False
        l0, r0, t0 = self._last
        dl = left - l0
        dr = right - r0
        self._last = (left, right, t)
        if abs(dl) > self.max_step or abs(dr) > self.max_step:
            self.resets += 1
            self.v = 0.0
            self.w = 0.0
            self._hist.clear()
            self._hist.append((t, self._dist, self._turn))
            return False
        ds = (dl + dr) / 2.0
        dyaw = (dr - dl) / self.track_width
        # Midpoint integration.
        mid = self.yaw + dyaw / 2.0
        self.x += ds * math.cos(mid)
        self.y += ds * math.sin(mid)
        self.yaw = normalize_angle(self.yaw + dyaw)
        self._dist += ds
        self._turn += dyaw
        self._hist.append((t, self._dist, self._turn))
        # Keep the oldest sample that is still >= vel_window old.
        while len(self._hist) > 2 and t - self._hist[1][0] >= self.vel_window:
            self._hist.popleft()
        t0, d0, a0 = self._hist[0]
        span = t - t0
        if span > 1e-6:
            self.v = (self._dist - d0) / span
            self.w = (self._turn - a0) / span
        return True


def yaw_to_quaternion(yaw):
    """Return (x, y, z, w) for a rotation about Z."""
    return (0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0))
