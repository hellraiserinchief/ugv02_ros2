import math

import pytest

from ugv02_bringup.fan import FanCurve


def make(**kw):
    args = dict(temp_on=50.0, temp_full=70.0, min_duty=0.4, hysteresis=4.0,
                kick_duty=1.0, kick_s=2.0, stale_s=5.0, failsafe_duty=1.0)
    args.update(kw)
    return FanCurve(**args)


def feed(fan, temp, t):
    fan.on_temperature(temp, t)
    return fan.update(t)


def test_curve_shape():
    fan = make()
    assert fan.curve(30.0) == 0.0
    assert fan.curve(49.9) == 0.0
    assert fan.curve(50.0) == pytest.approx(0.4)
    assert fan.curve(60.0) == pytest.approx(0.7)
    assert fan.curve(70.0) == 1.0
    assert fan.curve(95.0) == 1.0


def test_waiting_then_failsafe_without_temperature():
    fan = make()
    assert fan.update(0.0) is None
    assert fan.update(4.9) is None
    assert fan.reason == 'waiting'
    assert fan.update(5.1) == 1.0
    assert fan.reason == 'stale'


def test_cool_stays_off():
    fan = make()
    for t in range(10):
        assert feed(fan, 41.5, float(t)) == 0.0
    assert fan.reason == 'auto'


def test_kick_start_then_curve():
    fan = make()
    assert feed(fan, 40.0, 0.0) == 0.0
    assert feed(fan, 55.0, 1.0) == 1.0          # start: kick
    assert fan.reason == 'kick'
    assert feed(fan, 55.0, 2.5) == 1.0          # still within kick_s
    assert feed(fan, 55.0, 3.1) == pytest.approx(0.55)
    assert fan.reason == 'auto'
    assert feed(fan, 56.0, 4.0) == pytest.approx(0.58)   # running: no new kick


def test_hysteresis_no_hunting_and_stop():
    fan = make()
    feed(fan, 50.5, 0.0)
    feed(fan, 50.5, 3.0)                         # past the kick
    for i, temp in enumerate([50.0, 49.5, 50.2, 49.0, 48.0, 47.0, 46.6]):
        # jitter and a slow fall stay inside 4 C: still running at the 50.5 C duty
        assert feed(fan, temp, 4.0 + i) == pytest.approx(fan.curve(50.5))
    # more than 4 C below: t_eff follows at temp + 4 = 50.4 C, still above temp_on
    assert feed(fan, 46.4, 20.0) == pytest.approx(fan.curve(50.4))
    assert feed(fan, 45.9, 21.0) == 0.0          # t_eff 49.9 < temp_on: off
    assert feed(fan, 49.0, 22.0) == 0.0          # rising again, below temp_on: stays off
    assert feed(fan, 50.0, 23.0) == 1.0          # back on: kicked again


def test_stale_goes_failsafe_and_recovers():
    fan = make()
    feed(fan, 40.0, 0.0)
    assert fan.update(5.5) == 1.0
    assert fan.reason == 'stale'
    assert feed(fan, 40.0, 6.0) == 0.0
    assert fan.reason == 'auto'


def test_manual_override_floor_and_kick():
    fan = make()
    feed(fan, 40.0, 0.0)
    assert fan.update(1.0, manual=0.2) == 1.0    # floored to 0.4, kicked from 0
    assert fan.update(3.5, manual=0.2) == pytest.approx(0.4)
    assert fan.reason == 'manual'
    assert fan.update(4.0, manual=0.0) == 0.0
    assert fan.update(5.0, manual=7.0) == 1.0    # clamped


def test_non_finite_temperature_ignored():
    fan = make()
    feed(fan, 60.0, 0.0)
    fan.on_temperature(float('nan'), 1.0)
    fan.on_temperature(None, 1.0)
    assert fan.t_eff == 60.0
    assert fan.temp_at == 0.0


def test_bad_config():
    with pytest.raises(ValueError):
        make(temp_full=50.0)
    with pytest.raises(ValueError):
        make(min_duty=0.0)
    with pytest.raises(ValueError):
        make(stale_s=0)
