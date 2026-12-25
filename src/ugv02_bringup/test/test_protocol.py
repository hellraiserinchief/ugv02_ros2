import json
import math

import pytest

from ugv02_bringup import protocol as p


def _decode(b):
    assert b.endswith(b'\n')
    return json.loads(b.decode('ascii'))


def test_encode_ros_ctrl():
    assert _decode(p.encode_ros_ctrl(0.2, -0.5)) == {'T': 13, 'X': 0.2, 'Z': -0.5}


def test_encode_wheel_speeds():
    assert _decode(p.encode_wheel_speeds(-0.1, 0.3)) == {'T': 1, 'L': -0.1, 'R': 0.3}


def test_twist_to_wheels():
    assert p.twist_to_wheels(0.3, 0.0, 0.2) == (0.3, 0.3)
    left, right = p.twist_to_wheels(0.0, 1.0, 0.2)
    assert left == pytest.approx(-0.1) and right == pytest.approx(0.1)


def test_startup_commands():
    cmds = [_decode(c) for c in p.startup_commands(50)]
    assert {'T': 143, 'cmd': 0} in cmds
    assert {'T': 131, 'cmd': 1} in cmds
    assert {'T': 142, 'cmd': 50} in cmds
    assert {'T': 142, 'cmd': 50} not in [_decode(c) for c in p.startup_commands(None)]


@pytest.mark.parametrize('value,limit,expected', [
    (0.5, 0.4, 0.4), (-0.5, 0.4, -0.4), (0.1, 0.4, 0.1),
    (float('nan'), 0.4, 0.0), (float('inf'), 0.4, 0.0), (None, 0.4, 0.0),
])
def test_clamp(value, limit, expected):
    assert p.clamp(value, limit) == expected


GOOD = {'T': 1001, 'L': 0, 'R': 0, 'ax': 0, 'ay': 0, 'az': 8192,
        'gx': 0, 'gy': 0, 'gz': 164, 'mx': 10, 'my': -20, 'mz': 30,
        'odl': 150, 'odr': 250, 'v': 1180}


def test_parse_feedback_good_and_scaling():
    fb = p.parse_feedback(json.dumps(GOOD).encode() + b'\r\n')
    assert fb is not None
    assert fb.accel[2] == pytest.approx(9.8)
    assert fb.gyro[2] == pytest.approx(math.radians(10.0))   # 164 LSB = 10 dps
    assert fb.mag == pytest.approx((1.5, -3.0, 4.5))
    assert fb.odom_left == pytest.approx(1.5)
    assert fb.odom_right == pytest.approx(2.5)
    assert fb.voltage == pytest.approx(11.8)


def test_parse_feedback_optional_fields():
    d = dict(GOOD)
    for k in ('mx', 'my', 'mz', 'v'):
        del d[k]
    fb = p.parse_feedback(json.dumps(d))
    assert fb.mag is None and fb.voltage is None


@pytest.mark.parametrize('line', [
    b'', b'\n', b'garbage', b'{"T":1001,"ax":', b'\xff\xfe{', b'[1,2]', b'"str"',
    b'{"T":13,"X":0.1,"Z":0}', b'{"T":"x"}', b'{"no_t":1}',
    json.dumps(dict(GOOD, odl='abc')).encode(),
    json.dumps(dict(GOOD, ax=True)).encode(),
    json.dumps({k: v for k, v in GOOD.items() if k != 'odr'}).encode(),
])
def test_parse_feedback_rejects(line):
    assert p.parse_feedback(line) is None


def test_parse_feedback_string_t():
    assert p.parse_feedback(json.dumps(dict(GOOD, T='1001'))) is not None


def test_odometry_first_sample_is_baseline():
    o = p.DiffDriveOdometry(0.2)
    assert o.update(5.0, 5.0, 0.0) is False
    assert (o.x, o.y, o.yaw) == (0.0, 0.0, 0.0)


def test_odometry_straight():
    o = p.DiffDriveOdometry(0.2)
    o.update(0.0, 0.0, 0.0)
    for i in range(1, 11):
        o.update(0.1 * i, 0.1 * i, 0.5 * i)
    assert o.x == pytest.approx(1.0)
    assert o.y == pytest.approx(0.0)
    assert o.yaw == pytest.approx(0.0)
    assert o.v == pytest.approx(0.2)


def test_odometry_spin_in_place():
    tw = 0.2
    o = p.DiffDriveOdometry(tw)
    o.update(0.0, 0.0, 0.0)
    arc = math.pi / 2 * tw / 2      # each side travels this for a 90 deg turn
    o.update(-arc, arc, 1.0)
    assert o.yaw == pytest.approx(math.pi / 2)
    assert o.x == pytest.approx(0.0, abs=1e-9)
    assert o.w == pytest.approx(math.pi / 2)


def test_odometry_quarter_circle():
    tw, r = 0.2, 1.0
    o = p.DiffDriveOdometry(tw, max_step=10)
    o.update(0.0, 0.0, 0.0)
    n = 200
    for i in range(1, n + 1):
        th = math.pi / 2 * i / n
        o.update((r - tw / 2) * th, (r + tw / 2) * th, i * 0.05)
    assert o.x == pytest.approx(1.0, abs=1e-3)
    assert o.y == pytest.approx(1.0, abs=1e-3)
    assert o.yaw == pytest.approx(math.pi / 2)


def test_odometry_counter_reset_rebaselines():
    o = p.DiffDriveOdometry(0.2)
    o.update(10.0, 10.0, 0.0)
    o.update(10.1, 10.1, 0.1)
    assert o.update(0.0, 0.0, 0.2) is False     # ESP32 rebooted
    assert o.resets == 1
    o.update(0.1, 0.1, 0.3)
    assert o.x == pytest.approx(0.2)


def test_odometry_rejects_bad_track():
    with pytest.raises(ValueError):
        p.DiffDriveOdometry(0.0)


def test_yaw_to_quaternion():
    x, y, z, w = p.yaw_to_quaternion(math.pi)
    assert (x, y) == (0.0, 0.0)
    assert z == pytest.approx(1.0) and w == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize('line', [
    b'{"T":Infinity}', b'{"T":1e999}', b'{"T":NaN}',
    json.dumps(dict(GOOD, odl=float('nan'))).encode(),
    json.dumps(dict(GOOD, odr=float('inf'))).encode(),
    json.dumps(dict(GOOD, gz=float('-inf'))).encode(),
    json.dumps(dict(GOOD, v=float('nan'))).encode(),
])
def test_parse_feedback_rejects_non_finite(line):
    assert p.parse_feedback(line) is None


def test_odometry_velocity_window_smooths_coarse_counts():
    # 0.2 m/s with 1 cm counts at 20 Hz: per-sample deltas alternate 0 / 1 cm.
    o = p.DiffDriveOdometry(0.2, vel_window=0.25)
    o.update(0.0, 0.0, 0.0)
    vs = []
    for i in range(1, 41):
        t = i * 0.05
        c = math.floor(0.2 * t * 100 + 1e-9) / 100.0
        o.update(c, c, t)
        if t >= 0.5:
            vs.append(o.v)
    assert min(vs) >= 0.12 and max(vs) <= 0.28   # raw differencing would swing 0..0.2+
    assert sum(vs) / len(vs) == pytest.approx(0.2, abs=0.02)


def test_odometry_reset_clears_velocity_history():
    o = p.DiffDriveOdometry(0.2)
    o.update(5.0, 5.0, 0.0)
    o.update(5.01, 5.01, 0.05)
    o.update(0.0, 0.0, 0.10)        # reset
    o.update(0.01, 0.01, 0.15)
    assert o.v == pytest.approx(0.2)


def test_scale_to_limit_keeps_ratio():
    left, right = p.scale_to_limit((0.2, 0.6), 0.4)
    assert right == pytest.approx(0.4) and left == pytest.approx(0.4 / 3)
    assert p.scale_to_limit((-0.1, 0.3), 0.4) == (-0.1, 0.3)
    assert p.scale_to_limit((0.0, 0.0), 0.4) == (0.0, 0.0)


def test_encode_io_pwm():
    assert json.loads(p.encode_io_pwm(255, 0)) == {'T': 132, 'IO4': 255, 'IO5': 0}
    assert p.encode_io_pwm(1, 2).endswith(b'\n')
    # clamped and rounded; junk -> 0
    assert json.loads(p.encode_io_pwm(300, -5)) == {'T': 132, 'IO4': 255, 'IO5': 0}
    assert json.loads(p.encode_io_pwm(99.6, None)) == {'T': 132, 'IO4': 100, 'IO5': 0}
    assert json.loads(p.encode_io_pwm(float('nan'), float('inf')))['IO4'] == 0
