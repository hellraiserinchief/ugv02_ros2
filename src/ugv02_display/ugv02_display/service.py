"""ugv02-oled: the TX2 status display service (host side, no ROS).

Runs from boot to shutdown under systemd, as root, with the host's Python
3.6. Until the robot is fully up it shows the boot checklist; after that it
rotates through the screens, inserting an alert screen while any alert is
active. ROS data comes from the status file the ugv02_status node writes
into /run/ugv02 (a folder mounted into the container).

Clean low-battery shutdown: ugv02_power (in the container) keeps
/run/ugv02/shutdown.json fresh while the TX2 pack is too low. This service,
being root on the host, shows a countdown and then writes the poweroff marker
(so the driver turns the fan off instead of its fail-safe) and runs
systemctl poweroff. A request that disappears or goes stale cancels it.

    sudo PYTHONPATH=src/ugv02_display python3 -m ugv02_display.service --help
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time

from . import screens
from .alerts import AlertRules
from .oled import Device, FrameBuffer
from .status import read_status
from .sysinfo import HostInfo


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description='UGV02 TX2 status OLED service')
    ap.add_argument('--bus', type=int, default=1)
    ap.add_argument('--addr', type=lambda s: int(s, 0), default=0x3C, help='7-bit address')
    ap.add_argument('--controller', default='sh1106', choices=['sh1106', 'ssd1306'])
    ap.add_argument('--flip', action='store_true', help='rotate 180 degrees')
    ap.add_argument('--contrast', type=int, default=0xCF)
    ap.add_argument('--period', type=float, default=4.0, help='seconds per screen')
    ap.add_argument('--boot-hold', type=float, default=180.0,
                    help='show the boot checklist until everything is up, at most this long (s)')
    ap.add_argument('--status-file', default='/run/ugv02/status.json')
    ap.add_argument('--ros-stale', type=float, default=10.0, help='status file max age (s)')
    ap.add_argument('--ros-grace', type=float, default=90.0,
                    help="after the container starts, wait this long before 'ROS: no status' (s)")
    ap.add_argument('--wifi-if', default='wlan0')
    ap.add_argument('--peer', default='192.168.1.10', help='workstation IP to ping ("" = off)')
    ap.add_argument('--container', default='ugv02_ros2')
    ap.add_argument('--rover-warn', type=float, default=10.5, help='rover pack V (3S: 10.5)')
    ap.add_argument('--rover-crit', type=float, default=9.9)
    ap.add_argument('--rover-full', type=float, default=12.6, help='top of the battery bar')
    ap.add_argument('--tx2-warn', type=float, default=None, help='TX2 supply V (off by default)')
    ap.add_argument('--temp-warn', type=float, default=80.0)
    ap.add_argument('--temp-crit', type=float, default=90.0)
    ap.add_argument('--shutdown-file', default='/run/ugv02/shutdown.json',
                    help='low-battery shutdown request from ugv02_power ("" = ignore)')
    ap.add_argument('--shutdown-countdown', type=float, default=15.0,
                    help='seconds of on-screen warning before powering off')
    ap.add_argument('--poweroff-marker', default='/run/ugv02/poweroff',
                    help='touched just before powering off (the driver then stops the fan)')
    ap.add_argument('--no-poweroff', action='store_true',
                    help='show the low-battery countdown but never power off')
    return ap.parse_args(argv)


def log(msg):
    sys.stderr.write('ugv02-oled: %s\n' % msg)
    sys.stderr.flush()


def system_stopping():
    try:
        out = subprocess.run(['systemctl', 'is-system-running'], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=1.0)
    except (OSError, subprocess.SubprocessError):
        return False
    return out.stdout.decode().strip() == 'stopping'


class Service(object):

    def __init__(self, args):
        self.args = args
        self.dev = None
        self.dev_warned = False
        self.fb = FrameBuffer()
        self.info = HostInfo(wifi_if=args.wifi_if, container=args.container, peer=args.peer or None)
        self.rules = AlertRules(rover_warn=args.rover_warn, rover_crit=args.rover_crit,
                                tx2_warn=args.tx2_warn, temp_warn=args.temp_warn,
                                temp_crit=args.temp_crit, ros_stale_s=args.ros_stale,
                                ros_grace_s=args.ros_grace)
        self.started = time.monotonic()   # not wall time: NTP can jump the clock at boot
        self.booted = False
        self.running = True
        # A request counts only while ugv02_power keeps replacing the file (every 1 s).
        # The countdown must outlast that window, so one stray sighting can't power off.
        self.fresh_s = 5.0
        self.countdown = max(float(args.shutdown_countdown), self.fresh_s + 1.0)
        self.shutdown_at = None     # monotonic deadline while a request is active
        self.shutdown_info = None
        self.powering_off = False   # systemctl poweroff succeeded
        self.poweroff_retry_at = 0.0
        self.no_poweroff_logged = False
        self.req_sig = None         # (inode, mtime_ns) of the request file last seen
        self.req_changed = None     # monotonic time it last changed

    def open_display(self):
        if self.dev is not None:
            return True
        a = self.args
        try:
            dev = Device(a.bus, a.addr, a.controller, flip=a.flip)
            try:
                dev.set_contrast(a.contrast)
            except OSError:
                dev.close()
                raise
            self.dev = dev
        except OSError as e:
            if not self.dev_warned:
                log('no display on /dev/i2c-%d @0x%02x (%s); retrying every 10 s' % (a.bus, a.addr, e))
                self.dev_warned = True
            self.dev = None
            return False
        log('display on /dev/i2c-%d @0x%02x (%s)' % (a.bus, a.addr, a.controller))
        self.dev_warned = False
        return True

    def show(self):
        try:
            self.dev.show(self.fb)
        except OSError as e:
            log('display write failed (%s); reopening' % e)
            self.drop_display()

    def drop_display(self):
        if self.dev is not None:
            self.dev.close()
        self.dev = None

    def frame(self, now, host, ros, ros_age, mono=None):
        """Draw the screen for wall time now into self.fb; returns its name."""
        mono = time.monotonic() if mono is None else mono
        fb = self.fb
        fb.clear()
        alerts = self.rules.evaluate(host, ros, ros_age)
        if not self.booted:
            self.booted = (screens.boot_complete(host, ros)
                           or mono - self.started > self.args.boot_hold)
            if not self.booted:
                screens.draw_status(fb, host, ros, bool(alerts), now)
                return 'status'
        # One slot per period; while alerts are active every odd slot is the alert
        # screen. Even slots still step through all five screens (0, 2, 4, 1, 3).
        slot = int(now // self.args.period)
        name = screens.SCREENS[slot % len(screens.SCREENS)][0]
        if alerts and slot % 2:
            name = 'alerts'
        if name == 'alerts':
            screens.draw_alerts(fb, alerts, blink_on=int(now * 2) % 2 == 0)
        elif name == 'power':
            screens.draw_power(fb, host, ros, bool(alerts), now,
                               rover_range=(self.args.rover_crit, self.args.rover_full))
        else:
            dict(screens.SCREENS)[name](fb, host, ros, bool(alerts), now)
        return name

    def read_shutdown_request(self, now, mono):
        """The request dict if the file exists and is fresh, else None.

        ugv02_power replaces the file every second. Freshness is judged on the
        monotonic clock (the file must have changed within fresh_s, 5 s), because the
        wall clock can jump at boot or when NTP corrects it. A file seen for the
        first time must also have a recent mtime."""
        path = self.args.shutdown_file
        if not path:
            return None
        try:
            st = os.stat(path)
        except OSError:
            self.req_sig = None
            return None
        sig = (st.st_ino, st.st_mtime_ns)
        if sig != self.req_sig:
            first = self.req_sig is None
            self.req_sig = sig
            self.req_changed = mono if (not first or abs(now - st.st_mtime) <= self.fresh_s) else None
        if self.req_changed is None or mono - self.req_changed > self.fresh_s:
            return None
        try:
            with open(path) as f:
                data = json.load(f)
        except (OSError, IOError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def check_shutdown(self, now, mono):
        """Track the request; returns seconds left (or None when no request). Powers off at 0."""
        if self.powering_off:
            return 0.0              # keep showing "powering off" until systemd stops us
        req = self.read_shutdown_request(now, mono)
        if req is None:
            if self.shutdown_at is not None:
                log('low-battery shutdown cancelled (request withdrawn or stale)')
                self.shutdown_at = None
                self.no_poweroff_logged = False
            return None
        if self.shutdown_at is None:
            self.shutdown_at = mono + self.countdown
            log('low-battery shutdown requested: %s; powering off in %.0f s'
                % (req, self.countdown))
        self.shutdown_info = req
        left = self.shutdown_at - mono
        if left <= 0 and mono >= self.poweroff_retry_at:
            if self.args.no_poweroff:
                if not self.no_poweroff_logged:
                    log('low-battery shutdown due, but --no-poweroff is set')
                    self.no_poweroff_logged = True
            elif self.poweroff():
                self.powering_off = True
            else:
                self.poweroff_retry_at = mono + 30.0
        return max(0.0, left)

    def poweroff(self):
        """Touch the marker and run systemctl poweroff. True if it was accepted."""
        try:
            with open(self.args.poweroff_marker, 'w') as f:
                f.write('low battery\n')
        except (OSError, IOError) as e:
            log('cannot write %s (%s)' % (self.args.poweroff_marker, e))
        log('low battery: systemctl poweroff')
        try:
            ok = subprocess.run(['systemctl', 'poweroff'], timeout=10.0).returncode == 0
        except (OSError, subprocess.SubprocessError) as e:
            log('systemctl poweroff failed: %s' % e)
            ok = False
        if not ok:
            log('poweroff was not accepted; retrying in 30 s while the request stays fresh')
            try:   # without a shutdown, a later container stop must keep the fan fail-safe
                os.remove(self.args.poweroff_marker)
            except OSError:
                pass
        return ok

    def draw_shutdown(self, left):
        info = self.shutdown_info or {}
        volts = info.get('voltage')
        self.fb.clear()
        screens.draw_message(self.fb, 'LOW BATT',
                             ('%.1fV ' % volts if isinstance(volts, (int, float)) else '')
                             + ('off in %ds' % int(left + 0.999) if left > 0 else 'powering off'))

    def run(self):
        try:
            os.makedirs(os.path.dirname(self.args.status_file), exist_ok=True)
        except OSError as e:
            log('cannot create %s (%s); ROS status unavailable until it exists'
                % (os.path.dirname(self.args.status_file), e))
        retry_at = 0.0
        while self.running:
            now = time.time()
            # First, and whether or not a display is present: a dead OLED must not
            # stop the low-battery shutdown.
            left = self.check_shutdown(now, time.monotonic())
            if self.dev is None:
                if now < retry_at:
                    time.sleep(0.5)
                    continue
                if not self.open_display():
                    retry_at = now + 10.0
                    continue
                self.fb.clear()
                screens.draw_message(self.fb, 'UGV02', 'starting up' + '…')
                self.show()
            if left is not None:
                self.draw_shutdown(left)
                if self.dev is not None:
                    self.show()
                time.sleep(0.5)
                continue
            host = self.info.collect()
            ros, age = read_status(self.args.status_file, self.args.ros_stale)
            self.frame(now, host, ros, age)
            if self.dev is not None:
                self.show()
            time.sleep(0.5)
        self.finish()

    def finish(self):
        if self.dev is None:
            return
        try:
            self.fb.clear()
            if system_stopping():
                screens.draw_message(self.fb, 'Bye', 'shutting down' + '…')
                self.dev.show(self.fb)
            else:
                self.dev.show(self.fb)
                self.dev.power(False)
        except OSError:
            pass
        self.drop_display()

    def stop(self, *_):
        self.running = False


def main(argv=None):
    svc = Service(parse_args(argv))
    signal.signal(signal.SIGTERM, svc.stop)
    signal.signal(signal.SIGINT, svc.stop)
    svc.run()


if __name__ == '__main__':
    main()
