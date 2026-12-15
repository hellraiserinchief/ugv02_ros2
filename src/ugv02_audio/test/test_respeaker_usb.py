import math
import struct

import pytest

from ugv02_audio.respeaker_usb import PARAMETERS, ReSpeakerUsb, doa_to_yaw


class FakeDev(object):
    """Records ctrl_transfer calls and answers from a table keyed by (id, cmd)."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def ctrl_transfer(self, request_type, request, value, index, length, timeout):
        self.calls.append((request_type, request, value, index, length))
        return bytearray(struct.pack('<ii', *self.answers[(index, value)]))


def test_read_int_parameters_use_seeed_encoding():
    # Seeed tuning.py: cmd = 0x80 | offset, | 0x40 for ints; wIndex = parameter id
    dev = FakeDev({(21, 0xC0): (271, 0), (19, 0xC0 | 32): (1, 0), (19, 0xC0 | 22): (0, 0)})
    mic = ReSpeakerUsb(dev)
    assert mic.doa() == 271
    assert mic.voice_active() is True
    assert mic.speech_detected() is False
    assert dev.calls[0] == (0xC0, 0, 0xC0, 21, 8)


def test_float_parameter_scaling(monkeypatch):
    monkeypatch.setitem(PARAMETERS, 'TESTFLOAT', (19, 39, 'float'))
    dev = FakeDev({(19, 0x80 | 39): (3, -1)})
    assert ReSpeakerUsb(dev).read('TESTFLOAT') == pytest.approx(1.5)


@pytest.mark.parametrize('angle, offset, reverse, expected_deg', [
    (0, 0.0, False, 0.0),
    (90, 0.0, False, 90.0),
    (270, 0.0, False, -90.0),
    (180, 0.0, False, 180.0),
    (90, 0.0, True, -90.0),
    (180, 0.0, True, 180.0),
    (0, 90.0, False, 90.0),
    (350, 20.0, False, 10.0),
])
def test_doa_to_yaw(angle, offset, reverse, expected_deg):
    yaw = doa_to_yaw(angle, offset, reverse)
    assert -math.pi < yaw <= math.pi
    assert math.degrees(yaw) == pytest.approx(expected_deg, abs=1e-9)
