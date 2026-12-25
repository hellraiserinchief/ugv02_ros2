"""Host status for the OLED: network, boot stages, TX2 power and health (no ROS).

Runs as root on the TX2 host (some sysfs files are root-only). Every reader
is best effort: a failure gives None, never an exception, so the display
keeps working whatever is broken; showing what is broken is its job.
Python 3.6, standard library only.
"""
import fcntl
import glob
import os
import socket
import struct
import subprocess
import threading
import time

INA3221_GLOB = '/sys/bus/i2c/drivers/ina3221x/*/iio:device*'
THERMAL_ROOT = '/sys/class/thermal'
THERMAL_IGNORE = ('PMIC-Die', 'thermal-fan-est')
SIOCGIFADDR = 0x8915


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except (OSError, IOError):
        return None


def _run(cmd, timeout=2.0):
    """stdout of cmd, or None if it fails or isn't installed."""
    try:
        out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return out.stdout.decode('utf-8', 'replace').strip()


def ip_address(ifname):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        packed = struct.pack('256s', ifname[:15].encode())
        return socket.inet_ntoa(fcntl.ioctl(s.fileno(), SIOCGIFADDR, packed)[20:24])
    except (OSError, IOError):
        return None
    finally:
        s.close()


def wifi_signal_dbm(ifname, path='/proc/net/wireless'):
    text = _read(path)
    if not text:
        return None
    for line in text.splitlines():
        if line.strip().startswith(ifname + ':'):
            try:
                return int(float(line.split()[3]))
            except (IndexError, ValueError):
                return None
    return None


def vdd_in(root_glob=INA3221_GLOB, rail='VDD_IN'):
    """(volts, amps, watts) of the TX2 module input rail, or None."""
    for dev in sorted(glob.glob(root_glob)):
        for ch in range(3):
            if _read(os.path.join(dev, 'rail_name_%d' % ch)) != rail:
                continue
            mv = _read(os.path.join(dev, 'in_voltage%d_input' % ch))
            ma = _read(os.path.join(dev, 'in_current%d_input' % ch))
            mw = _read(os.path.join(dev, 'in_power%d_input' % ch))
            try:
                return float(mv) / 1000.0, float(ma) / 1000.0, float(mw) / 1000.0
            except (TypeError, ValueError):
                return None
    return None


def hottest_zone(root=THERMAL_ROOT, ignore=THERMAL_IGNORE):
    """(name, celsius) of the hottest thermal zone, or None."""
    best = None
    for zone in glob.glob(os.path.join(root, 'thermal_zone*')):
        name = _read(os.path.join(zone, 'type'))
        temp = _read(os.path.join(zone, 'temp'))
        if name is None or temp is None or name in ignore:
            continue
        try:
            c = int(temp) / 1000.0
        except ValueError:
            continue
        if best is None or c > best[1]:
            best = (name, c)
    return best


def mem_used_pct(path='/proc/meminfo'):
    info = {}
    for line in (_read(path) or '').splitlines():
        parts = line.split()
        if len(parts) >= 2:
            info[parts[0].rstrip(':')] = int(parts[1])
    try:
        return 100.0 * (1.0 - float(info['MemAvailable']) / info['MemTotal'])
    except (KeyError, ZeroDivisionError):
        return None


def disk_free_gb(path):
    try:
        st = os.statvfs(path)
    except OSError:
        return None
    return st.f_bavail * st.f_frsize / 1e9


class HostInfo(object):
    """Collects host status. The slow checks (docker, ping, iwgetid) run in a
    background thread every slow_period s, so they never stall the display."""

    def __init__(self, wifi_if='wlan0', ssd='/mnt/ssd', container='ugv02_ros2',
                 peer=None, slow_period=5.0):
        self.wifi_if = wifi_if
        self.ssd = ssd
        self.container = container
        self.peer = peer
        self.slow_period = slow_period
        self.slow = {}
        self._thread = None

    def _slow_checks(self):
        docker = _run(['systemctl', 'is-active', 'docker']) == 'active'
        status = None
        if docker:
            status = _run(['docker', 'ps', '--filter', 'name=^%s$' % self.container,
                           '--format', '{{.Status}}']) or None
        peer_ok = None
        if self.peer:
            peer_ok = _run(['ping', '-c', '1', '-W', '1', self.peer], timeout=3.0) is not None
        return {
            'docker': docker,
            'container': status,
            'ssid': _run(['iwgetid', '-r']) or None,
            'peer_ok': peer_ok,
        }

    def _slow_loop(self):
        while True:
            self.slow = self._slow_checks()   # one assignment: readers see old or new
            time.sleep(self.slow_period)

    def collect(self, background=True):
        """background=False runs the slow checks inline once (selftest, tests)."""
        if not background:
            self.slow = self._slow_checks()
        elif self._thread is None:
            self._thread = threading.Thread(target=self._slow_loop, name='slow_checks')
            self._thread.daemon = True
            self._thread.start()
        load = (_read('/proc/loadavg') or '').split()
        uptime = (_read('/proc/uptime') or '').split()
        info = {
            'hostname': socket.gethostname(),
            'ip': ip_address(self.wifi_if),
            'signal_dbm': wifi_signal_dbm(self.wifi_if),
            'ssd': os.path.ismount(self.ssd),
            'disk_free_gb': disk_free_gb(self.ssd) if os.path.ismount(self.ssd) else None,
            'vdd_in': vdd_in(),
            'hottest': hottest_zone(),
            'load': float(load[0]) if load else None,
            'mem_pct': mem_used_pct(),
            'uptime_s': float(uptime[0]) if uptime else None,
            'peer': self.peer,
        }
        info.update(self.slow)
        return info
