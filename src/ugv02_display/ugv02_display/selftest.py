"""OLED self-test: exercises every feature of the display and of the code.

Run on the TX2 host with the status service stopped (two programs writing
to the display at once garble it):

    sudo systemctl stop ugv02-oled          # if installed
    cd /mnt/ssd/ugv02_ros2
    PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest
    PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest --step   # Enter between tests
    PYTHONPATH=src/ugv02_display python3 -m ugv02_display.selftest --only font,screens
    sudo systemctl start ugv02-oled

No sudo needed for users in the i2c group. Each test prints what you should see. Exit code 0 means every frame was
sent without an I2C error; what the screen shows you judge by eye.
"""
import argparse
import subprocess
import sys
import time

from . import screens
from .alerts import CRIT, WARN
from .font5x7 import SYMBOLS
from .oled import HEIGHT, WIDTH, Device, FrameBuffer
from .sysinfo import HostInfo

NOW = time.time()

FAKE_HOST = {
    'hostname': 'ugv02-tx2', 'ip': '192.168.1.107', 'signal_dbm': -58, 'ssid': 'HomeWiFi',
    'ssd': True, 'disk_free_gb': 312.4, 'vdd_in': (19.08, 0.31, 5.9),
    'hottest': ('BCPU-therm', 47.5), 'load': 0.42, 'mem_pct': 37.0, 'uptime_s': 7384,
    'peer': '192.168.1.10', 'peer_ok': True, 'docker': True, 'container': 'Up 2 hours',
}
FAKE_ROS = {
    'rover_v': 11.84, 'esp32': True, 'lidar': True, 'audio': True, 'scan_hz': 7.1,
    'odom_hz': 20.0, 'tx2': {'v': 12.9, 'a': 0.82, 'w': 10.6, 'src': 'external INA219'},
    'nodes': 6, 'fan': 0.55, 'last_log': {'level': 'W', 'node': 'ugv02_driver', 'age': 42.0,
                             'msg': 'serial read timeout on /dev/ugv_esp32, reconnecting in 2 s'},
}
BOOTING_HOST = dict(FAKE_HOST, container=None, uptime_s=21)


class Tester(object):

    def __init__(self, dev, step):
        self.dev = dev
        self.fb = FrameBuffer()
        self.step = step
        self.frames = 0

    def show(self):
        self.dev.show(self.fb)
        self.frames += 1

    def expect(self, what, seconds=2.0):
        print('    expect: %s' % what)
        if self.step:
            try:
                input('    [Enter] for the next test ')
            except EOFError:
                pass
        else:
            time.sleep(seconds)

    def draw(self, fn, *args, **kwargs):
        self.fb.clear()
        fn(self.fb, *args, **kwargs)
        self.show()


# --- the tests ---------------------------------------------------------------

def t_pixels(t):
    t.fb.clear(on=True); t.show()
    t.expect('every pixel lit: look for dead (dark) pixels')
    t.fb.clear(); t.show()
    t.expect('every pixel dark: look for stuck (lit) pixels, especially the edge columns', 1.5)


def t_patterns(t):
    for inverse in (False, True):
        t.fb.clear()
        for y in range(HEIGHT):
            for x in range(WIDTH):
                t.fb.pixel(x, y, ((x // 4 + y // 4) % 2 == 0) != inverse)
        t.show()
        t.expect('checkerboard of 4x4 squares%s' % (', inverted' if inverse else ''), 1.2)
    t.fb.clear()
    for x in range(0, WIDTH, 2):
        t.fb.vline(x, 0, HEIGHT)
    t.show()
    t.expect('fine vertical stripes, 1 px wide, even across the whole width', 1.5)


def t_geometry(t):
    fb = t.fb
    fb.clear()
    fb.rect(0, 0, WIDTH, HEIGHT)
    fb.hline(0, HEIGHT // 2, WIDTH)
    fb.vline(WIDTH // 2, 0, HEIGHT)
    for label, x, y in (('TL', 3, 3), ('TR', WIDTH - 15, 3), ('BL', 3, HEIGHT - 10),
                        ('BR', WIDTH - 15, HEIGHT - 10)):
        fb.text(x, y, label)
    fb.text(WIDTH // 2 + 4, 12, 'UP ^')
    t.show()
    t.expect('a complete 1 px border on all four sides, a centred cross, TL/TR/BL/BR in their '
             'corners and readable text (if mirrored or upside down: try --flip)', 3.0)


def t_contrast(t):
    fb = t.fb
    for level in list(range(0, 256, 17)) + list(range(255, -1, -17)):
        fb.clear()
        fb.rect(0, 0, WIDTH, HEIGHT, fill=True)
        fb.rect(10, 22, WIDTH - 20, 20, on=False, fill=True)
        fb.text(16, 28, 'contrast %3d' % level)
        t.show()
        t.dev.set_contrast(level)
        time.sleep(0.12)
    t.dev.set_contrast(0xCF)
    t.expect('the screen faded from dim to bright and back (the change is subtle on some '
             'modules)', 0.5)


def t_invert(t):
    t.draw(screens.draw_message, 'Invert', 'hardware inverse')
    for inverted in (True, False, True, False):
        t.dev.set_invert(inverted)
        time.sleep(0.6)
    t.expect('the screen flipped between white-on-black and black-on-white twice', 0.5)


def t_flip(t, flipped):
    t.draw(screens.draw_message, 'Flip', 'rotated 180 deg')
    t.dev.set_flip(not flipped)
    t.show()  # flipping changes the column mapping, so redraw
    t.expect('the text upside down (the module rotated 180 degrees)', 1.5)
    t.dev.set_flip(flipped)
    t.show()
    t.expect('the right way up again', 1.0)


def t_font(t):
    chars = [chr(c) for c in range(32, 127)] + sorted(SYMBOLS)
    per_screen = 21 * 7
    for start in range(0, len(chars), per_screen):
        t.fb.clear()
        t.fb.text(0, 0, 'Font %d/%d' % (start // per_screen + 1,
                                        (len(chars) + per_screen - 1) // per_screen))
        chunk = chars[start:start + per_screen]
        for i in range(0, len(chunk), 21):
            t.fb.text(0, 9 + (i // 21) * 8, ''.join(chunk[i:i + 21]))
        t.show()
        t.expect('the character set: ASCII space..~ then check, cross, degree, ellipsis and '
                 'block symbols, all crisp and none touching', 3.0)


def t_scales(t):
    fb = t.fb
    fb.clear()
    fb.text(0, 0, 'Scale 1: 21 columns!')
    fb.text(0, 10, 'Scale 2', scale=2)
    fb.text(0, 28, '12.6V', scale=3)
    fb.text(100, 32, 'x3')
    t.show()
    t.expect('text in three sizes, edges blocky but even', 2.5)


def t_graphics(t):
    fb = t.fb
    for i in range(21):
        frac = i / 20.0
        fb.clear()
        fb.text(0, 0, 'bars %3d%%' % int(frac * 100))
        fb.bar(0, 12, WIDTH, 8, frac)
        fb.bar(0, 24, WIDTH // 2, 6, 1.0 - frac)
        fb.rect(70, 24, 20, 20)
        fb.rect(96, 24, 20, 20, fill=True)
        for k in range(0, 30, 3):
            fb.pixel(4 + k, 40 + k // 3)
        fb.invert_area(0, 52, int(WIDTH * frac), 12)
        fb.text(2, 54, 'invert_area')
        t.show()
        time.sleep(0.05)
    t.expect('bars filling and emptying, hollow and filled boxes, a dotted slope and a band '
             'that inverts the text below it', 1.0)


def t_speed(t):
    start = time.time()
    n = 0
    while time.time() - start < 2.0:
        t.fb.clear()
        x = int((time.time() - start) / 2.0 * (WIDTH - 16))
        t.fb.rect(x, 24, 16, 16, fill=True)
        t.show()
        n += 1
    fps = n / (time.time() - start)
    t.draw(screens.draw_message, '%.0f fps' % fps, 'full-frame refresh')
    print('    measured %.1f full frames per second' % fps)
    t.expect('a box slid left to right, then the frame rate (about 15-40 fps at 400 kHz I2C; '
             'the status screens need only 2)', 2.0)
    return fps


def t_screens(t, period):
    cases = [
        ('boot checklist while booting', screens.draw_status, (BOOTING_HOST, None, False, NOW)),
        ('status, everything up', screens.draw_status, (FAKE_HOST, FAKE_ROS, False, NOW)),
        ('network: IP, Wi-Fi, signal bar, workstation reachable', screens.draw_network,
         (FAKE_HOST, FAKE_ROS, False, NOW)),
        ('power: big rover voltage and bar, TX2 V A W from the INA219', screens.draw_power,
         (FAKE_HOST, FAKE_ROS, False, NOW)),
        ('power with no ROS: rover --, TX2 from VDD_IN', screens.draw_power,
         (FAKE_HOST, None, False, NOW)),
        ('health: temperature, load, RAM bar, SSD, uptime', screens.draw_health,
         (FAKE_HOST, FAKE_ROS, False, NOW)),
        ('ROS: nodes, rates and the last warning wrapped over 3 lines', screens.draw_ros,
         (FAKE_HOST, FAKE_ROS, False, NOW)),
        ('ROS with no status file: a hint', screens.draw_ros, (FAKE_HOST, None, False, NOW)),
        ('header with "!" (an alert is active)', screens.draw_health,
         (FAKE_HOST, FAKE_ROS, True, NOW)),
        ('warning alert screen', screens.draw_alerts, ([(WARN, 'Rover batt low 10.3V')],)),
    ]
    for what, fn, args in cases:
        t.draw(fn, *args)
        t.expect(what, period)
    alerts = [(CRIT, 'ROVER BATT 9.7V'), (CRIT, 'TX2 HOT 92°C'), (WARN, 'ROS: no status')]
    for i in range(8):
        t.draw(screens.draw_alerts, alerts, i % 2 == 0)
        time.sleep(0.5)
    t.expect('critical alert screen, blinking, three alerts listed', 0.5)
    t.draw(screens.draw_message, 'Bye', 'shutting down…')
    t.expect('the shutdown message', period)


def t_live(t, period):
    print('    reading this TX2 (docker and ping checks take a moment)...')
    host = HostInfo().collect(background=False)
    for name, fn in screens.SCREENS:
        t.draw(fn, host, None, False, time.time())
        t.expect('live %s screen for this TX2 (ROS shown as missing)' % name, period)


def t_power(t):
    t.draw(screens.draw_message, 'Sleep', 'off for 2 s')
    time.sleep(1.0)
    t.dev.power(False)
    time.sleep(2.0)
    t.dev.power(True)
    t.expect('the screen went dark for 2 s and came back with the same image', 1.0)


TESTS = ['pixels', 'patterns', 'geometry', 'contrast', 'invert', 'flip', 'font', 'scales',
         'graphics', 'speed', 'screens', 'live', 'power']


def service_active():
    try:
        out = subprocess.run(['systemctl', 'is-active', 'ugv02-oled'], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=3.0)
    except (OSError, subprocess.SubprocessError):
        return False
    return out.stdout.decode().strip() == 'active'


def main(argv=None):
    ap = argparse.ArgumentParser(description='UGV02 OLED self-test')
    ap.add_argument('--bus', type=int, default=1)
    ap.add_argument('--addr', type=lambda s: int(s, 0), default=0x3C, help='7-bit address')
    ap.add_argument('--controller', default='sh1106', choices=['sh1106', 'ssd1306'])
    ap.add_argument('--flip', action='store_true')
    ap.add_argument('--step', action='store_true', help='wait for Enter after each test')
    ap.add_argument('--period', type=float, default=2.5, help='seconds per screen')
    ap.add_argument('--only', help='comma-separated tests: ' + ','.join(TESTS))
    ap.add_argument('--leave', action='store_true', help="don't blank the display at the end")
    ap.add_argument('--force', action='store_true', help='run even if ugv02-oled is active')
    args = ap.parse_args(argv)

    selected = TESTS if not args.only else [s.strip() for s in args.only.split(',')]
    unknown = [s for s in selected if s not in TESTS]
    if unknown:
        ap.error('unknown test(s) %s; choose from %s' % (', '.join(unknown), ', '.join(TESTS)))
    if service_active() and not args.force:
        print('ugv02-oled is running and would fight over the display. Stop it first:\n'
              '    sudo systemctl stop ugv02-oled    (or pass --force)')
        return 2

    try:
        dev = Device(args.bus, args.addr, args.controller, flip=args.flip)
    except OSError as e:
        print('cannot open the display on /dev/i2c-%d @0x%02x: %s\n'
              'check the wiring and `sudo i2cdetect -y -r %d`' % (args.bus, args.addr, e, args.bus))
        return 1
    t = Tester(dev, args.step)
    print('OLED self-test: /dev/i2c-%d @0x%02x, %s%s'
          % (args.bus, args.addr, args.controller, ', flipped' if args.flip else ''))
    start = time.time()
    interrupted = False
    try:
        for i, name in enumerate(selected, 1):
            print('[%d/%d] %s' % (i, len(selected), name))
            if name == 'flip':
                t_flip(t, args.flip)
            elif name in ('screens', 'live'):
                globals()['t_' + name](t, args.period)
            else:
                globals()['t_' + name](t)
    except KeyboardInterrupt:
        print('\ninterrupted')
        interrupted = True
    except OSError as e:
        print('I2C error after %d frames: %s (loose wire or bad pull-ups?)' % (t.frames, e))
        return 1
    finally:
        try:
            dev.set_invert(False)
            dev.set_contrast(0xCF)
            if not args.leave:
                t.fb.clear()
                dev.show(t.fb)
        except OSError:
            pass
        dev.close()
    if interrupted:
        return 130
    print('done: %d frames in %.0f s, no I2C errors' % (t.frames, time.time() - start))
    return 0


if __name__ == '__main__':
    sys.exit(main())
