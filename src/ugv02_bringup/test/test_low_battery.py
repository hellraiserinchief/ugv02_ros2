import json

from ugv02_bringup.low_battery import LowBattery, remove_request, write_request


def run(lb, volts, t0, t1, step=1.0):
    actions = []
    t = t0
    while t <= t1:
        a = lb.update(volts, t)
        if a:
            actions.append((t, a))
        t += step
    return actions


def test_mains_never_triggers():
    lb = LowBattery(shutdown_v=12.0, delay_s=30.0)
    assert run(lb, 19.1, 0, 600) == []


def test_sustained_low_requests_once_after_delay():
    lb = LowBattery(shutdown_v=12.0, delay_s=30.0, tau_s=0)
    assert run(lb, 12.8, 0, 10) == []
    acts = run(lb, 11.9, 11, 100)
    assert acts == [(41, 'request')]          # 30 s after first going low, only once
    assert lb.requested


def test_brief_sag_does_not_trigger():
    lb = LowBattery(shutdown_v=12.0, delay_s=30.0, tau_s=5.0)
    run(lb, 12.6, 0, 20)
    for t in range(21, 25):                    # 4 s dip to 11.0 V (inrush, load spike)
        assert lb.update(11.0, float(t)) is None
    assert run(lb, 12.6, 25, 200) == []


def test_recovery_cancels_with_hysteresis():
    lb = LowBattery(shutdown_v=12.0, delay_s=10.0, recover_v=0.3, tau_s=0)
    assert run(lb, 11.8, 0, 20)[0][1] == 'request'
    assert run(lb, 12.1, 21, 40) == []         # above 12.0 but below 12.3: keep it
    assert run(lb, 13.5, 41, 45) == [(41, 'cancel')]
    assert not lb.requested


def test_garbage_and_disabled():
    lb = LowBattery(shutdown_v=12.0, delay_s=5.0, tau_s=0)
    for t in range(0, 60):
        assert lb.update(0.0 if t % 2 else float('nan'), float(t)) is None
    off = LowBattery(shutdown_v=0)
    assert run(off, 11.0, 0, 100) == []


def test_occasional_glitch_does_not_postpone():
    lb = LowBattery(shutdown_v=12.0, delay_s=30.0, tau_s=0)
    acts = []
    for t in range(0, 60):
        v = float('nan') if t % 5 == 4 else 11.8
        a = lb.update(v, float(t))
        if a:
            acts.append((t, a))
    assert acts == [(30, 'request')]


def test_long_garbage_restarts_hold():
    lb = LowBattery(shutdown_v=12.0, delay_s=30.0, tau_s=0)
    run(lb, 11.8, 0, 20)
    run(lb, 0.0, 21, 40)                        # 20 s of no valid sensor
    assert run(lb, 11.8, 41, 100)[0] == (71, 'request')


def test_request_file(tmp_path):
    p = str(tmp_path / 'shutdown.json')
    write_request(p, {'voltage': 11.9})
    assert json.load(open(p)) == {'voltage': 11.9}
    remove_request(p)
    remove_request(p)                           # missing is fine
