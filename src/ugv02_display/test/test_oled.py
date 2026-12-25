import pytest

from ugv02_display.font5x7 import UNKNOWN, glyph
from ugv02_display.oled import HEIGHT, WIDTH, Device, FrameBuffer, text_width


class FakeBus(object):
    def __init__(self):
        self.writes = []

    def __call__(self, data):
        self.writes.append(bytes(data))

    def commands(self):
        return [w[1] for w in self.writes if w[0] == 0x00]

    def data(self):
        return [w[1:] for w in self.writes if w[0] == 0x40]


def test_font_covers_ascii_and_symbols():
    for c in range(32, 127):
        assert len(glyph(chr(c))) == 5
    assert glyph(' ') == b'\x00' * 5
    assert glyph('✓') != UNKNOWN and glyph('°') != UNKNOWN
    assert glyph('中') == UNKNOWN


def test_pixel_bit_layout_and_bounds():
    fb = FrameBuffer()
    fb.pixel(0, 0)
    fb.pixel(5, 9)
    fb.pixel(-1, 0)
    fb.pixel(WIDTH, HEIGHT)  # ignored, no IndexError
    assert fb.buf[0] == 0x01
    assert fb.buf[WIDTH + 5] == 0x02
    assert fb.get(5, 9) and not fb.get(5, 8)
    fb.pixel(5, 9, on=False)
    assert not fb.get(5, 9)


def test_rect_text_bar_invert():
    fb = FrameBuffer()
    fb.rect(0, 0, 4, 3)
    assert fb.get(0, 0) and fb.get(3, 2) and not fb.get(1, 1)
    end = fb.text(10, 10, 'AB')
    assert end == 10 + text_width('AB')
    assert any(fb.get(x, y) for x in range(10, 22) for y in range(10, 17))
    fb.clear()
    fb.bar(0, 0, 12, 4, 0.5)
    assert fb.get(5, 1) and not fb.get(7, 1)
    fb.bar(0, 10, 12, 4, 7.0)  # clamped
    fb.clear()
    fb.invert_area(0, 0, 2, 2)
    assert fb.get(1, 1) and not fb.get(2, 2)
    fb.invert_area(120, 60, 50, 50)  # clipped, no error


def test_scaled_text_is_bigger():
    a, b = FrameBuffer(), FrameBuffer()
    a.text(0, 0, '8')
    b.text(0, 0, '8', scale=2)
    count = lambda fb: sum(bin(x).count('1') for x in fb.buf)
    assert count(b) == 4 * count(a)


def test_device_init_and_sh1106_offset():
    bus = FakeBus()
    dev = Device(controller='sh1106', writer=bus)
    cmds = bus.commands()
    assert cmds[0] == 0xAE and cmds[-1] == 0xAF  # off ... on
    assert 0xA1 in cmds and 0xC8 in cmds        # normal orientation
    bus.writes[:] = []
    fb = FrameBuffer()
    fb.clear(on=True)
    dev.show(fb)
    cmds = bus.commands()
    assert cmds[:3] == [0xB0, 0x02, 0x10]       # page 0, column 2
    assert sum(len(d) for d in bus.data()) == WIDTH * HEIGHT // 8
    assert all(d == b'\xff' * len(d) for d in bus.data())


def test_device_ssd1306_flip_contrast_invert_power():
    bus = FakeBus()
    dev = Device(controller='ssd1306', flip=True, writer=bus)
    assert 0xA0 in bus.commands() and 0xC0 in bus.commands()
    bus.writes[:] = []
    dev.show(FrameBuffer())
    assert bus.commands()[:3] == [0xB0, 0x00, 0x10]
    bus.writes[:] = []
    dev.set_contrast(999)
    dev.set_invert(True)
    dev.power(False)
    assert bus.commands() == [0x81, 0xFF, 0xA7, 0xAE]


def test_unknown_controller():
    with pytest.raises(ValueError):
        Device(controller='st7735', writer=FakeBus())
