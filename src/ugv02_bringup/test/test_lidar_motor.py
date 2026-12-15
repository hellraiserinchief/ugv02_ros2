import os
import pty

from ugv02_bringup import lidar_motor


def test_usage_errors():
    assert lidar_motor.main([]) == 2
    assert lidar_motor.main(['spin']) == 2
    assert lidar_motor.main(['stop', 'a', 'b']) == 2


def test_missing_port_is_clean_error():
    assert lidar_motor.main(['stop', '/nonexistent/rplidar', '--force']) == 1


def test_non_tty_is_clean_error():
    # termios.error is not an OSError on Python 3.6
    assert lidar_motor.main(['stop', '/dev/null', '--force']) == 1


def test_port_users_fake_proc(tmp_path):
    dev = tmp_path / 'ttyUSB0'
    dev.write_text('')
    other = tmp_path / 'other'
    other.write_text('')
    for pid, target in (('4000001', dev), ('4000002', other)):
        fd_dir = tmp_path / 'proc' / pid / 'fd'
        fd_dir.mkdir(parents=True)
        os.symlink(str(target), str(fd_dir / '3'))
    (tmp_path / 'proc' / 'self').mkdir()
    assert lidar_motor.port_users(str(dev), proc=str(tmp_path / 'proc')) == [4000001]


def test_busy_port_left_alone():
    master, slave = pty.openpty()
    path = os.ttyname(slave)
    os.close(slave)
    ready_r, ready_w = os.pipe()
    done_r, done_w = os.pipe()
    holder = os.fork()
    if holder == 0:  # child holds the port open, like a running rplidar_node
        status = 1
        try:
            os.close(ready_r)
            os.close(done_w)
            fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
            os.write(ready_w, b'r')
            os.read(done_r, 1)
            os.close(fd)
            status = 0
        finally:
            os._exit(status)  # never return into the pytest session
    os.close(ready_w)  # so a dead child gives EOF instead of a hang
    os.close(done_r)
    try:
        assert os.read(ready_r, 1) == b'r', 'holder process failed to open the pty'
        assert lidar_motor.port_users(path) == [holder]
        assert lidar_motor.main(['stop', path]) == 3
    finally:
        try:
            os.write(done_w, b'd')
        except OSError:
            pass
        os.waitpid(holder, 0)
        for fd in (master, ready_r, done_w):
            os.close(fd)
