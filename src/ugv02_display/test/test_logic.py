import json
import os
import time

from ugv02_display import screens
from ugv02_display.alerts import CRIT, WARN, AlertRules, Threshold
from ugv02_display.oled import FrameBuffer
from ugv02_display.selftest import BOOTING_HOST, FAKE_HOST, FAKE_ROS
from ugv02_display.status import Rate, StatusTracker, read_status, write_atomic
from ugv02_display.sysinfo import hottest_zone, mem_used_pct, vdd_in, wifi_signal_dbm


def test_threshold_hysteresis():
    t = Threshold(10.5, 0.2)
    assert not t.update(10.6)
    assert t.update(10.4)
    assert t.update(10.6)       # still below limit + margin
    assert not t.update(10.8)
    assert not t.update(None)
    high = Threshold(80.0, 3.0, below=False)
    assert high.update(81) and high.update(78) and not high.update(76)


def test_alert_rules():
    rules = AlertRules(rover_warn=10.5, rover_crit=9.9, tx2_warn=12.0, ros_grace_s=0.0)
    assert rules.evaluate(FAKE_HOST, FAKE_ROS, 1.0) == []
    ros = dict(FAKE_ROS, rover_v=10.2, tx2={'v': 11.5})
    alerts = rules.evaluate(dict(FAKE_HOST, hottest=('GPU', 95.0)), ros, 1.0)
    assert alerts[0][0] == CRIT and 'HOT' in alerts[0][1]
    assert (WARN, 'Rover batt low 10.2V') in alerts
    assert (WARN, 'TX2 supply 11.5V') in alerts
    alerts = rules.evaluate(dict(FAKE_HOST, ssd=False), dict(FAKE_ROS, rover_v=9.5), 1.0)
    assert [a[0] for a in alerts] == [CRIT, CRIT]
    # container running but no ROS status
    assert (WARN, 'ROS: no status') in rules.evaluate(FAKE_HOST, None, None)
    assert rules.evaluate(dict(FAKE_HOST, container=None), None, None) == []
    # grace period after the container appears (build + launch)
    patient = AlertRules(ros_grace_s=60.0)
    assert patient.evaluate(FAKE_HOST, None, None) == []


def test_boot_checks():
    assert not screens.boot_complete(BOOTING_HOST, None)
    assert screens.boot_complete(FAKE_HOST, FAKE_ROS)
    assert not screens.boot_complete(dict(FAKE_HOST, container='Exited (1) 2 min ago'), FAKE_ROS)


def test_every_screen_renders_with_full_and_empty_data():
    now = time.time()
    for host, ros in ((FAKE_HOST, FAKE_ROS), (FAKE_HOST, None), ({}, None), (BOOTING_HOST, {})):
        for _name, draw in screens.SCREENS:
            fb = FrameBuffer()
            draw(fb, host, ros, True, now)
            assert any(fb.buf)
    fb = FrameBuffer()
    screens.draw_alerts(fb, [(CRIT, 'x' * 40)] * 6, blink_on=False)
    screens.draw_message(fb, 'Bye', 'y' * 40)


def test_long_text_is_fitted_not_cut_misleadingly():
    drawn = []

    class Spy(FrameBuffer):
        def text(self, x, y, s, scale=1, on=True):
            drawn.append(s)
            return FrameBuffer.text(self, x, y, s, scale, on)
    screens.draw_status(Spy(), dict(FAKE_HOST, hostname='a-very-long-hostname'), FAKE_ROS, False, 0)
    assert any(s.endswith('192.168.1.107') and len(s) <= 21 for s in drawn)
    drawn[:] = []
    log = dict(FAKE_ROS['last_log'], age=45000.0)
    screens.draw_ros(Spy(), FAKE_HOST, dict(FAKE_ROS, last_log=log), False, 0)
    assert any(s.endswith(' ago') and len(s) <= 21 for s in drawn)


def test_wrap_and_duration():
    assert screens.wrap('a bb ccc', 4, 3) == ['a bb', 'ccc']
    lines = screens.wrap('word ' * 30, 21, 3)
    assert len(lines) == 3 and lines[-1].endswith('…')
    assert all(len(l) <= 21 for l in lines)
    assert screens.wrap('x' * 30, 10, 5) == ['x' * 10] * 3
    assert screens.fmt_duration(None) == '--'
    assert screens.fmt_duration(59) == '59s'
    assert screens.fmt_duration(7384) == '2h03m'
    assert screens.fmt_duration(90000) == '1d01h'


def test_rate_and_tracker():
    r = Rate(window=5.0)
    assert r.hz(0.0) == 0.0
    for i in range(11):
        r.tick(100.0 + i * 0.1)
    assert abs(r.hz(101.0) - 10.0) < 1e-6
    assert r.hz(200.0) == 0.0 and not r.fresh(200.0, 3.0)
    assert r.hz(104.5) == 0.0          # stopped 3.5 s ago: stale even inside the window

    t = StatusTracker(stale_s=3.0, battery_tau=10.0)
    t.on_battery(12.0, 0.0)
    t.on_battery(10.0, 1.0)         # surge: moves only 10% of the way
    assert abs(t.rover_v - 11.8) < 1e-6
    t.on_tx2(12.9, -0.8, 'external INA219', 1.0)
    t.on_log(20, 'n', 'info ignored', 1.0)
    t.on_log(40, 'ugv02_driver', 'boom', 1.0)
    t.on_fan(0.55, 1.0)
    snap = t.snapshot(2.0)
    assert snap['fan'] == 0.55
    assert snap['esp32'] and snap['rover_v'] is not None
    assert snap['tx2']['a'] == 0.8 and abs(snap['tx2']['w'] - 10.32) < 1e-6
    assert snap['last_log'] == {'level': 'E', 'node': 'ugv02_driver', 'msg': 'boom', 'age': 1.0}
    stale = t.snapshot(10.0)
    assert not stale['esp32'] and stale['rover_v'] is None and stale['tx2'] is None
    assert stale['fan'] is None
    t.on_fan(float('nan'), 10.0)
    assert t.snapshot(10.0)['fan'] is None
    screens.draw_health(FrameBuffer(), FAKE_HOST, dict(FAKE_ROS, fan=float('inf')), False, 0)
    json.dumps(stale)


def test_status_file_round_trip(tmp_path):
    path = str(tmp_path / 'status.json')
    assert read_status(path, 10.0) == (None, None)
    write_atomic(path, {'rover_v': 11.1})
    data, age = read_status(path, 10.0)
    assert data == {'rover_v': 11.1} and age < 5
    assert read_status(path, 10.0, now=time.time() + 60)[0] is None   # stale
    with open(path, 'w') as f:
        f.write('{half')
    assert read_status(path, 10.0) == (None, None)
    assert os.listdir(str(tmp_path)) == ['status.json']


def test_sysinfo_parsers(tmp_path):
    wireless = tmp_path / 'wireless'
    wireless.write_text('Inter-| sta-|\n face | tus |\n wlan0: 0000   50.  -60.  -256 0 0\n')
    assert wifi_signal_dbm('wlan0', str(wireless)) == -60
    assert wifi_signal_dbm('wlan1', str(wireless)) is None
    assert wifi_signal_dbm('wlan0', str(tmp_path / 'missing')) is None

    dev = tmp_path / 'drv' / '0-0040' / 'iio:device0'
    dev.mkdir(parents=True)
    for name, value in (('rail_name_0', 'VDD_IN'), ('in_voltage0_input', '19096'),
                        ('in_current0_input', '210'), ('in_power0_input', '4010')):
        (dev / name).write_text(value + '\n')
    assert vdd_in(str(tmp_path / 'drv' / '*' / 'iio:device*')) == (19.096, 0.21, 4.01)
    assert vdd_in(str(tmp_path / 'none' / '*')) is None

    for i, (name, temp) in enumerate((('CPU', '45500'), ('PMIC-Die', '100000'), ('GPU', 'bad'))):
        z = tmp_path / 'thermal' / ('thermal_zone%d' % i)
        z.mkdir(parents=True)
        (z / 'type').write_text(name)
        (z / 'temp').write_text(temp)
    assert hottest_zone(str(tmp_path / 'thermal')) == ('CPU', 45.5)

    mem = tmp_path / 'meminfo'
    mem.write_text('MemTotal: 1000 kB\nMemAvailable: 250 kB\n')
    assert mem_used_pct(str(mem)) == 75.0


def test_service_boot_gating_and_alert_rotation(tmp_path):
    from ugv02_display.service import Service, parse_args
    svc = Service(parse_args(['--status-file', str(tmp_path / 's.json'), '--period', '1',
                              '--boot-hold', '100', '--peer', '']))
    m0, t0 = svc.started, 1000.0
    assert svc.frame(t0 + 1, BOOTING_HOST, None, None, m0 + 1) == 'status'
    assert not svc.booted
    # everything up: rotates through the five screens
    seen = [svc.frame(t0 + 2 + i, FAKE_HOST, FAKE_ROS, 1.0, m0 + 2 + i) for i in range(5)]
    assert svc.booted and sorted(seen) == sorted(n for n, _ in screens.SCREENS)
    # with an alert, every other slot is the alert screen and all five still appear
    low = dict(FAKE_ROS, rover_v=9.5)
    seen = [svc.frame(t0 + 20 + i, FAKE_HOST, low, 1.0) for i in range(10)]
    assert seen.count('alerts') == 5
    assert sorted(set(seen) - {'alerts'}) == sorted(n for n, _ in screens.SCREENS)
    # boot hold expires even if something never comes up
    svc2 = Service(parse_args(['--boot-hold', '5', '--peer', '']))
    svc2.frame(t0, BOOTING_HOST, None, None, svc2.started + 6)
    assert svc2.booted


def _svc(tmp_path, *extra):
    from ugv02_display import service
    args = service.parse_args(['--status-file', str(tmp_path / 's.json'),
                               '--shutdown-file', str(tmp_path / 'shutdown.json'),
                               '--poweroff-marker', str(tmp_path / 'poweroff'),
                               '--shutdown-countdown', '15'] + list(extra))
    return service, service.Service(args)


def _renew(tmp_path, volts=11.9):
    """What ugv02_power does every second: replace the file (new inode, new mtime)."""
    p = tmp_path / 'shutdown.json'
    tmp = tmp_path / 'shutdown.json.tmp'
    tmp.write_text('{"voltage": %s}' % volts)
    os.replace(str(tmp), str(p))


def test_low_battery_shutdown_countdown(tmp_path, monkeypatch):
    service, svc = _svc(tmp_path)
    calls = []

    class Done(object):
        returncode = 0
    monkeypatch.setattr(service.subprocess, 'run', lambda cmd, **kw: calls.append(cmd) or Done())
    now = time.time()
    assert svc.check_shutdown(now, 100.0) is None
    _renew(tmp_path)
    assert svc.check_shutdown(now, 100.0) == 15.0
    svc.draw_shutdown(15.0)                      # renders (no display needed)
    # withdrawn -> cancelled; a new request starts a fresh countdown
    (tmp_path / 'shutdown.json').unlink()
    assert svc.check_shutdown(now, 105.0) is None and svc.shutdown_at is None
    for mono in range(110, 125, 2):              # renewed every couple of seconds
        _renew(tmp_path)
        assert svc.check_shutdown(now, float(mono)) == 15.0 - (mono - 110)
    assert calls == []
    _renew(tmp_path)
    assert svc.check_shutdown(now, 125.0) == 0.0
    assert calls == [['systemctl', 'poweroff']] and (tmp_path / 'poweroff').exists()
    _renew(tmp_path)
    svc.check_shutdown(now, 126.0)
    assert len(calls) == 1                       # only once


def test_shutdown_request_must_be_renewed(tmp_path):
    service, svc = _svc(tmp_path)
    now = time.time()
    _renew(tmp_path)
    assert svc.check_shutdown(now, 0.0) == 15.0
    # the node died: the file stays but is not replaced -> stale after 5 s (monotonic)
    assert svc.check_shutdown(now, 4.5) is not None
    assert svc.check_shutdown(now, 6.0) is None and svc.shutdown_at is None
    # a leftover file with an old mtime is ignored on first sight, even if the
    # wall clock later jumps back past it
    _, svc2 = _svc(tmp_path)
    old = now - 120
    os.utime(str(tmp_path / 'shutdown.json'), (old, old))
    assert svc2.check_shutdown(now, 50.0) is None
    assert svc2.check_shutdown(old + 1, 51.0) is None


def test_poweroff_failure_retries_and_clears_marker(tmp_path, monkeypatch):
    service, svc = _svc(tmp_path)
    results = [1, 0]
    calls = []

    class R(object):
        def __init__(self, rc):
            self.returncode = rc
    monkeypatch.setattr(service.subprocess, 'run',
                        lambda cmd, **kw: calls.append(cmd) or R(results.pop(0)))
    now = time.time()
    _renew(tmp_path)
    svc.check_shutdown(now, 0.0)
    _renew(tmp_path)
    svc.check_shutdown(now, 15.0)                # due: first attempt fails
    assert len(calls) == 1 and not svc.powering_off
    assert not (tmp_path / 'poweroff').exists()  # fan fail-safe stays intact
    _renew(tmp_path)
    svc.check_shutdown(now, 30.0)                # within 30 s: no retry yet
    assert len(calls) == 1
    _renew(tmp_path)
    svc.check_shutdown(now, 45.5)                # retry succeeds
    assert len(calls) == 2 and svc.powering_off


def test_no_poweroff_mode_never_latches(tmp_path, monkeypatch):
    service, svc = _svc(tmp_path, '--no-poweroff')
    monkeypatch.setattr(service.subprocess, 'run', lambda *a, **k: 1 / 0)
    now = time.time()
    _renew(tmp_path)
    svc.check_shutdown(now, 0.0)
    _renew(tmp_path)
    assert svc.check_shutdown(now, 20.0) == 0.0
    (tmp_path / 'shutdown.json').unlink()
    assert svc.check_shutdown(now, 21.0) is None and svc.shutdown_at is None
