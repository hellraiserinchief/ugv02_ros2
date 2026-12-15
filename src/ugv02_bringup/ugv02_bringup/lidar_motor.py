#!/usr/bin/env python3
"""Start or stop the RPLidar A1 motor through the USB adapter's DTR line.

    lidar_motor stop [/dev/rplidar]
    lidar_motor start [/dev/rplidar]

The A1's motor runs while DTR is low (inactive). A freshly plugged-in adapter,
or a port closed with HUPCL set, leaves DTR low, so the motor spins with no
driver running. This opens the port, clears HUPCL so the line keeps its state
after close, sets (stop) or clears (start) DTR, and closes it again.

Standard library only, so the same file also runs on the TX2 host from the
udev rule (installed as /usr/local/sbin/ugv02-lidar-motor). Python 3.6 safe.
It refuses to touch a port another process has open (e.g. a running
rplidar_node), unless --force is given; that check needs root to see other
users' processes.
"""
import fcntl
import os
import struct
import sys
import termios

DEFAULT_PORT = '/dev/rplidar'


def port_users(port, proc='/proc'):
    """PIDs (other than ours) with an open fd on port. Best effort."""
    target = os.path.realpath(port)
    me = str(os.getpid())
    users = []
    for pid in os.listdir(proc):
        if not pid.isdigit() or pid == me:
            continue
        fd_dir = os.path.join(proc, pid, 'fd')
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            try:
                if os.readlink(os.path.join(fd_dir, fd)) == target:
                    users.append(int(pid))
                    break
            except OSError:
                continue
    return users


def set_motor(port, run):
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        attrs = termios.tcgetattr(fd)
        attrs[2] &= ~termios.HUPCL   # cflag: keep DTR as set after close
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        request = termios.TIOCMBIC if run else termios.TIOCMBIS
        fcntl.ioctl(fd, request, struct.pack('I', termios.TIOCM_DTR))
    finally:
        os.close(fd)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    force = '--force' in args
    args = [a for a in args if a != '--force']
    if not args or args[0] not in ('start', 'stop') or len(args) > 2:
        sys.stderr.write('usage: lidar_motor {start|stop} [port, default %s] [--force]\n'
                         % DEFAULT_PORT)
        return 2
    port = args[1] if len(args) == 2 else DEFAULT_PORT
    try:
        busy = [] if force else port_users(port)
        if busy:
            sys.stderr.write('lidar_motor: %s is in use by pid %s; not touching it '
                             '(--force to override)\n' % (port, ','.join(map(str, busy))))
            return 3
        set_motor(port, args[0] == 'start')
    except (OSError, termios.error) as e:
        sys.stderr.write('lidar_motor: %s: %s\n' % (port, e))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
