"""fake_esp32: bench simulator of the UGV02 ESP32 on a pseudo-terminal.

Streams T:1001 feedback at --rate Hz, integrates received T:13 / T:1
velocity commands into the cumulative odometer fields, and logs every
command it receives. Lets the driver be tested without hardware:

    ros2 run ugv02_bringup fake_esp32 --link /tmp/fake_esp32
    ros2 run ugv02_bringup ugv02_driver --ros-args -p port:=/tmp/fake_esp32
"""

import argparse
import json
import math
import os
import select
import sys
import threading
import time
import tty


class FakeEsp32(object):

    def __init__(self, track_width=0.20, rate=20.0, heartbeat=3.0):
        self.track_width = track_width
        self.period = 1.0 / rate
        self.heartbeat = heartbeat
        self.vl = 0.0
        self.vr = 0.0
        self.odl_m = 0.0
        self.odr_m = 0.0
        self.last_cmd = 0.0
        self.lock = threading.Lock()
        self.master, slave = os.openpty()
        tty.setraw(slave)
        self.slave_fd = slave          # keep open so the pty stays alive
        self.path = os.ttyname(slave)

    def handle(self, line):
        try:
            d = json.loads(line)
            t = int(d.get('T', -1))
            for k in ('X', 'Z', 'L', 'R'):
                if k in d and not math.isfinite(float(d[k])):
                    raise ValueError('non-finite %s' % k)
            with self.lock:
                if t == 13:
                    x, z = float(d['X']), float(d['Z'])
                    half = z * self.track_width / 2.0
                    self.vl, self.vr = x - half, x + half
                    self.last_cmd = time.monotonic()
                elif t == 1:
                    self.vl, self.vr = float(d['L']), float(d['R'])
                    self.last_cmd = time.monotonic()
                elif t == 132:
                    for k in ('IO4', 'IO5'):
                        if not 0 <= int(d[k]) <= 255:
                            raise ValueError('%s out of range' % k)
                elif t == 142:
                    ms = int(d['cmd'])
                    if ms > 0:
                        self.period = ms / 1000.0
        except (ValueError, TypeError, AttributeError, KeyError, OverflowError):
            log('bad line: %r' % line)
            return
        log('rx %s' % line)

    def reader(self):
        buf = b''
        while True:
            r, _, _ = select.select([self.master], [], [], 0.5)
            if not r:
                continue
            try:
                chunk = os.read(self.master, 1024)
            except OSError:
                time.sleep(0.1)
                continue
            buf += chunk
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                line = line.strip()
                if line:
                    self.handle(line.decode('utf-8', 'replace'))

    def step(self):
        with self.lock:
            if self.heartbeat > 0 and time.monotonic() - self.last_cmd > self.heartbeat:
                self.vl = self.vr = 0.0
            self.odl_m += self.vl * self.period
            self.odr_m += self.vr * self.period
            w = (self.vr - self.vl) / self.track_width
            fb = {
                'T': 1001, 'L': round(self.vl, 3), 'R': round(self.vr, 3),
                'ax': 0, 'ay': 0, 'az': 8192,
                'gx': 0, 'gy': 0, 'gz': int(round(w * 16.4 * 180.0 / 3.141592653589793)),
                'mx': 100, 'my': 0, 'mz': -300,
                'odl': int(round(self.odl_m * 100)), 'odr': int(round(self.odr_m * 100)),
                'v': 1180,
            }
        return (json.dumps(fb, separators=(',', ':')) + '\n').encode('ascii')

    def run(self):
        threading.Thread(target=self.reader, daemon=True).start()
        nxt = time.monotonic()
        while True:
            # Only write when the pty has room so we never block. The kernel still
            # buffers up to a few KB with no reader; the driver flushes it on open.
            _, w, _ = select.select([], [self.master], [], 0)
            if w:
                try:
                    os.write(self.master, self.step())
                except OSError:
                    pass
            nxt = max(nxt + self.period, time.monotonic())
            time.sleep(max(0.0, nxt - time.monotonic()))


def log(msg):
    sys.stdout.write('[fake_esp32] %s\n' % msg)
    sys.stdout.flush()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--link', default='/tmp/fake_esp32',
                    help='symlink to create pointing at the pty (default %(default)s)')
    ap.add_argument('--rate', type=float, default=20.0)
    ap.add_argument('--track-width', type=float, default=0.20)
    ap.add_argument('--heartbeat', type=float, default=3.0,
                    help='stop if no motion command for this many seconds (0=off)')
    args, _ = ap.parse_known_args(argv)   # ignore --ros-args if passed
    fake = FakeEsp32(args.track_width, args.rate, args.heartbeat)
    if args.link:
        try:
            os.remove(args.link)
        except OSError:
            pass
        os.symlink(fake.path, args.link)
    log('pty %s (link %s)' % (fake.path, args.link))
    try:
        fake.run()
    except KeyboardInterrupt:
        pass
    finally:
        if args.link and os.path.islink(args.link):
            os.remove(args.link)


if __name__ == '__main__':
    main()
