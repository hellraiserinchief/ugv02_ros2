"""Screen layouts for the 128x64 status OLED (no ROS, no I/O).

Each screen draws from two dicts: host (sysinfo.HostInfo.collect()) and ros
(the status file the ROS node writes, or None when it is missing or stale).
Any value can be None, shown as '--', because the screens are most useful
exactly when something is broken. Layout: an inverted 9-pixel header (title
and clock), then six 9-pixel text rows of 21 characters.
"""
import time

from .alerts import CRIT
from .oled import WIDTH, text_width

COLS = 21
ROW_Y = [10, 19, 28, 37, 46, 55]
OK, BAD = '✓', '✗'


def fmt(value, spec, unit=''):
    if value is None:
        return '--'
    return (spec % value) + unit


def line(fb, row, text, x=0):
    fb.text(x, ROW_Y[row], text[:COLS - x // 6])


def header(fb, title, alert=False, now=None):
    fb.rect(0, 0, WIDTH, 9, fill=True)
    fb.text(2, 1, title[:14], on=False)
    clock = time.strftime('%H:%M', time.localtime(now))
    right = ('! ' if alert else '') + clock
    fb.text(WIDTH - 2 - text_width(right), 1, right, on=False)


def mark(ok):
    if ok is None:
        return '?'
    return OK if ok else BAD


def fresh(ros, key):
    return ros.get(key) if ros else None


def boot_checks(host, ros):
    """Ordered (label, ok) pairs: ok is True, False, or None (unknown)."""
    container_up = bool(host.get('container')) and host['container'].startswith('Up')
    return [
        ('Network', host.get('ip') is not None),
        ('SSD', host.get('ssd')),
        ('Docker', host.get('docker')),
        ('Rover', container_up),
        ('ROS', ros is not None),
        ('ESP32', fresh(ros, 'esp32')),
        ('Lidar', fresh(ros, 'lidar')),
        ('Audio', fresh(ros, 'audio')),
    ]


def boot_complete(host, ros):
    """Network, SSD, Docker, the container and ROS status are all up."""
    return all(ok for _label, ok in boot_checks(host, ros)[:5])


def draw_status(fb, host, ros, alert, now):
    header(fb, 'UGV02 status', alert, now)
    ip = host.get('ip') or 'no IP'
    line(fb, 0, ('%s %s' % ((host.get('hostname') or '?')[:max(0, COLS - 1 - len(ip))], ip)).strip())
    checks = boot_checks(host, ros)
    for i, (label, ok) in enumerate(checks):
        col, row = divmod(i, 4)
        fb.text(col * 64, ROW_Y[1 + row], '%s %s' % (mark(ok), label))
    line(fb, 5, 'up %s' % fmt_duration(host.get('uptime_s')))


def draw_network(fb, host, ros, alert, now):
    header(fb, 'Network', alert, now)
    line(fb, 0, 'IP   %s' % (host.get('ip') or 'none'))
    line(fb, 1, 'WiFi %s' % (host.get('ssid') or 'not connected'))
    dbm = host.get('signal_dbm')
    line(fb, 2, 'Sig  %s' % fmt(dbm, '%d', ' dBm'))
    if dbm is not None:
        # -90 dBm (unusable) .. -40 dBm (excellent)
        fb.bar(78, ROW_Y[2], 50, 7, (dbm + 90) / 50.0)
    peer = host.get('peer')
    if peer:
        line(fb, 3, 'WS   %s %s' % (peer, mark(host.get('peer_ok'))))
    line(fb, 4, 'DDS  domain 42')
    line(fb, 5, 'ROS  %s' % ('status ok' if ros else 'no status'))


def draw_power(fb, host, ros, alert, now, rover_range=(9.9, 12.6)):
    header(fb, 'Power', alert, now)
    rover_v = fresh(ros, 'rover_v')
    fb.text(0, 11, 'Rover', )
    fb.text(36, 10, fmt(rover_v, '%.2f', 'V'), scale=2)
    if rover_v is not None:
        lo, hi = rover_range
        fb.bar(0, 27, WIDTH, 6, (rover_v - lo) / (hi - lo))
    tx2 = fresh(ros, 'tx2') or {}
    if tx2.get('v') is None and host.get('vdd_in'):
        v, a, w = host['vdd_in']
        tx2 = {'v': v, 'a': a, 'w': w, 'src': 'VDD_IN'}
    line(fb, 3, 'TX2 %s %s %s' % (fmt(tx2.get('v'), '%.1f', 'V'), fmt(tx2.get('a'), '%.2f', 'A'),
                                  fmt(tx2.get('w'), '%.1f', 'W')))
    line(fb, 4, 'src %s' % (tx2.get('src') or '--'))
    line(fb, 5, 'ESP32 %s' % ('online' if fresh(ros, 'esp32') else 'no data'))


def draw_health(fb, host, ros, alert, now):
    header(fb, 'Health', alert, now)
    hot = host.get('hottest')
    if hot:
        line(fb, 0, 'Temp %d°C %s' % (hot[1], hot[0][:10]))
    else:
        line(fb, 0, 'Temp --')
    fan = (ros or {}).get('fan')
    if not isinstance(fan, (int, float)) or fan != fan or abs(fan) == float('inf'):
        fan = '--'
    else:
        fan = 'off' if fan <= 0 else '%d%%' % round(min(fan, 1.0) * 100)
    line(fb, 1, 'Load %-6s Fan %s' % (fmt(host.get('load'), '%.2f'), fan))
    mem = host.get('mem_pct')
    line(fb, 2, 'RAM  %s' % fmt(mem, '%d', '%'))
    if mem is not None:
        fb.bar(78, ROW_Y[2], 50, 7, mem / 100.0)
    line(fb, 3, 'SSD  %s' % fmt(host.get('disk_free_gb'), '%.1f', ' GB free'))
    line(fb, 4, 'Up   %s' % fmt_duration(host.get('uptime_s')))
    line(fb, 5, 'Rover %s' % ((host.get('container') or 'not running')[:15]))


def draw_ros(fb, host, ros, alert, now):
    header(fb, 'ROS', alert, now)
    if not ros:
        line(fb, 0, 'No status from ROS.')
        line(fb, 2, 'Is the container')
        line(fb, 3, 'running with the')
        line(fb, 4, 'ugv02_status node?')
        return
    line(fb, 0, 'Nodes %s' % fmt(ros.get('nodes'), '%d'))
    line(fb, 1, 'scan %s  odom %s' % (fmt(ros.get('scan_hz'), '%.1f'), fmt(ros.get('odom_hz'), '%.1f')))
    log = ros.get('last_log')
    if not log:
        line(fb, 3, 'No warnings')
        return
    age = log.get('age')
    when = fmt_duration(age) + ' ago' if age is not None else ''
    node = (log.get('node') or '')[:max(1, COLS - 3 - len(when))]
    line(fb, 2, '%s %s %s' % (log.get('level', '?'), node, when))
    for i, chunk in enumerate(wrap(log.get('msg', ''), COLS, 3)):
        line(fb, 3 + i, chunk)


def draw_alerts(fb, alerts, blink_on=True):
    """Full-screen alert list; critical alerts blink the whole screen."""
    fb.rect(0, 0, WIDTH, 64)
    title = 'ALERT' if alerts and alerts[0][0] == CRIT else 'Warning'
    fb.text((WIDTH - text_width(title, 2)) // 2, 3, title, scale=2)
    for i, (_level, text) in enumerate(alerts[:4]):
        fb.text(3, 22 + i * 10, text[:COLS - 1])
    if alerts and alerts[0][0] == CRIT and not blink_on:
        fb.invert_area(0, 0, WIDTH, 64)


def draw_message(fb, big, small=''):
    fb.text((WIDTH - text_width(big, 2)) // 2, 18, big, scale=2)
    if small:
        fb.text(max(0, (WIDTH - text_width(small)) // 2), 40, small[:COLS])


SCREENS = [
    ('status', draw_status),
    ('network', draw_network),
    ('power', draw_power),
    ('health', draw_health),
    ('ros', draw_ros),
]


def fmt_duration(seconds):
    if seconds is None:
        return '--'
    s = int(seconds)
    if s < 60:
        return '%ds' % s
    if s < 3600:
        return '%dm' % (s // 60)
    if s < 86400:
        return '%dh%02dm' % (s // 3600, s % 3600 // 60)
    return '%dd%02dh' % (s // 86400, s % 86400 // 3600)


def wrap(text, width, max_lines):
    """Word-wrap text into at most max_lines lines; the last is cut with an ellipsis."""
    words = ' '.join(str(text).split()).split(' ')
    lines, cur = [], ''
    for w in words:
        while len(w) > width:  # hard-split very long words
            if cur:
                lines.append(cur)
                cur = ''
            lines.append(w[:width])
            w = w[width:]
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += ' ' + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:width - 1] + '…'
    return lines
