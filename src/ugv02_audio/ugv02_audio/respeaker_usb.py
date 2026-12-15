"""ReSpeaker Mic Array v2.0 USB control interface (no ROS).

Besides the USB sound card, the XVF-3000 exposes vendor control requests to
read and set its processing parameters. This mirrors the read path of Seeed's
tuning.py (github.com/respeaker/usb_4_mic_array) for the values we use:

    DOAANGLE        direction of arrival, 0..359 degrees (array's own frame)
    VOICEACTIVITY   1 while voice is detected (VAD)
    SPEECHDETECTED  1 while the ASR path detects speech

pyusb is imported only by find_device(), so this module (and its tests) work
without it. Python 3.6 compatible.

    respeaker_probe            # prints DOA / VAD 10x per second; Ctrl-C to stop
"""
import math
import struct
import sys
import time

VENDOR_ID = 0x2886
PRODUCT_ID = 0x0018

# name: (parameter id, offset, type), from Seeed's tuning.py PARAMETERS table.
PARAMETERS = {
    'DOAANGLE': (21, 0, 'int'),
    'VOICEACTIVITY': (19, 32, 'int'),
    'SPEECHDETECTED': (19, 22, 'int'),
}

# bmRequestType = CTRL_IN | CTRL_TYPE_VENDOR | CTRL_RECIPIENT_DEVICE
_REQUEST_IN = 0x80 | 0x40 | 0x00
_TIMEOUT_MS = 1000


class ReSpeakerUsb(object):
    """Reads parameters from a pyusb device (or anything with ctrl_transfer)."""

    def __init__(self, dev):
        self.dev = dev

    def read(self, name):
        param_id, offset, kind = PARAMETERS[name]
        cmd = 0x80 | offset
        if kind == 'int':
            cmd |= 0x40
        raw = self.dev.ctrl_transfer(_REQUEST_IN, 0, cmd, param_id, 8, _TIMEOUT_MS)
        value, exponent = struct.unpack('<ii', bytes(bytearray(raw)))
        if kind == 'int':
            return value
        return value * (2.0 ** exponent)

    def doa(self):
        return self.read('DOAANGLE')

    def voice_active(self):
        return bool(self.read('VOICEACTIVITY'))

    def speech_detected(self):
        return bool(self.read('SPEECHDETECTED'))


def find_device():
    """Return a ReSpeakerUsb for the first attached array, or None.

    Raises ImportError if pyusb isn't installed.
    """
    import usb.core  # noqa: deferred, optional dependency
    dev = usb.core.find(idVendor=VENDOR_ID, idProduct=PRODUCT_ID)
    return ReSpeakerUsb(dev) if dev is not None else None


def doa_to_yaw(angle_deg, offset_deg=0.0, reverse=False):
    """Convert the array's DOA angle to a yaw in the robot's frame, radians in (-pi, pi].

    The array's 0 direction and turning sense depend on how it is mounted:
    offset_deg rotates it, reverse flips clockwise/counter-clockwise. ROS
    (REP 103) yaw is counter-clockwise from +x (forward).
    """
    deg = (-angle_deg if reverse else angle_deg) + offset_deg
    yaw = math.atan2(math.sin(math.radians(deg)), math.cos(math.radians(deg)))
    return math.pi if yaw <= -math.pi else yaw  # keep 180 deg as +pi


def main():
    try:
        mic = find_device()
    except ImportError:
        sys.stderr.write('respeaker_probe: pyusb is not installed (apt python3-usb)\n')
        return 1
    if mic is None:
        sys.stderr.write('respeaker_probe: no ReSpeaker (%04x:%04x) found\n'
                         % (VENDOR_ID, PRODUCT_ID))
        return 1
    try:
        while True:
            print('DOA %3d deg   voice %d   speech %d'
                  % (mic.doa(), mic.voice_active(), mic.speech_detected()))
            sys.stdout.flush()
            time.sleep(0.1)
    except (KeyboardInterrupt, BrokenPipeError):  # Ctrl-C, or piped into head
        return 0


if __name__ == '__main__':
    sys.exit(main())
