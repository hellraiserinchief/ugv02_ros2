"""128x64 I2C OLED: a drawing framebuffer and an SH1106/SSD1306 device (no ROS).

FrameBuffer draws pixels, lines, boxes and 5x7 text (optionally scaled) into
memory. Device sends it to the display over /dev/i2c-N with plain ioctl/write,
using page addressing, which both controllers understand. The SH1106 has 132
columns of RAM and shows columns 2..129, hence its 2-column offset.

Standard library only, Python 3.6: the same file runs in the ROS container
and on the TX2 host (the boot-time status service).
"""
import fcntl
import os

from .font5x7 import glyph

WIDTH = 128
HEIGHT = 64
PAGES = HEIGHT // 8
I2C_SLAVE = 0x0703

CONTROLLERS = {'sh1106': 2, 'ssd1306': 0}  # name: column offset


class FrameBuffer(object):
    """Monochrome 128x64 image stored as 8 pages of 128 bytes (bit 0 = top)."""

    def __init__(self):
        self.buf = bytearray(WIDTH * PAGES)

    def clear(self, on=False):
        value = 0xFF if on else 0x00
        for i in range(len(self.buf)):
            self.buf[i] = value

    def pixel(self, x, y, on=True):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            i = (y // 8) * WIDTH + x
            bit = 1 << (y % 8)
            if on:
                self.buf[i] |= bit
            else:
                self.buf[i] &= ~bit & 0xFF

    def get(self, x, y):
        return bool(self.buf[(y // 8) * WIDTH + x] & (1 << (y % 8)))

    def hline(self, x, y, w, on=True):
        for i in range(x, x + w):
            self.pixel(i, y, on)

    def vline(self, x, y, h, on=True):
        for j in range(y, y + h):
            self.pixel(x, j, on)

    def rect(self, x, y, w, h, on=True, fill=False):
        if fill:
            for j in range(y, y + h):
                self.hline(x, j, w, on)
        else:
            self.hline(x, y, w, on)
            self.hline(x, y + h - 1, w, on)
            self.vline(x, y, h, on)
            self.vline(x + w - 1, y, h, on)

    def invert_area(self, x, y, w, h):
        for j in range(max(0, y), min(HEIGHT, y + h)):
            for i in range(max(0, x), min(WIDTH, x + w)):
                self.pixel(i, j, not self.get(i, j))

    def text(self, x, y, s, scale=1, on=True):
        """Draw s with its top-left at (x, y); returns the x after the text."""
        for ch in s:
            cols = glyph(ch)
            for cx in range(5):
                bits = cols[cx]
                for cy in range(7):
                    if bits & (1 << cy):
                        if scale == 1:
                            self.pixel(x + cx, y + cy, on)
                        else:
                            self.rect(x + cx * scale, y + cy * scale, scale, scale, on, True)
            x += 6 * scale
        return x

    def bar(self, x, y, w, h, fraction):
        """Outlined horizontal bar filled to fraction (0..1)."""
        fraction = max(0.0, min(1.0, fraction))
        self.rect(x, y, w, h)
        inner = int(round((w - 2) * fraction))
        if inner > 0:
            self.rect(x + 1, y + 1, inner, h - 2, fill=True)

    def pages(self):
        return [self.buf[p * WIDTH:(p + 1) * WIDTH] for p in range(PAGES)]


def text_width(s, scale=1):
    return 6 * scale * len(s)


class Device(object):
    """The physical display. writer is injectable for tests (bytes -> None)."""

    INIT = [0xAE,              # display off
            0xD5, 0x80,        # clock
            0xA8, 0x3F,        # multiplex: 64 rows
            0xD3, 0x00,        # display offset 0
            0x40,              # start line 0
            0x8D, 0x14,        # SSD1306 charge pump on (ignored by SH1106)
            0x20, 0x02,        # SSD1306 page addressing (ignored by SH1106)
            0xDA, 0x12,        # COM pins
            0xD9, 0xF1,        # pre-charge
            0xDB, 0x40,        # VCOMH
            0xA4,              # show RAM contents
            0xA6]              # normal (not inverted)

    def __init__(self, bus=1, address=0x3C, controller='sh1106', flip=False, writer=None):
        if controller not in CONTROLLERS:
            raise ValueError('controller must be one of %s' % sorted(CONTROLLERS))
        self.col_offset = CONTROLLERS[controller]
        self.fd = None
        if writer is None:
            self.fd = os.open('/dev/i2c-%d' % bus, os.O_RDWR)
            writer = self._write
        self.write = writer
        try:
            if self.fd is not None:
                # The ioctl doesn't touch the bus: a missing display fails on the first write.
                fcntl.ioctl(self.fd, I2C_SLAVE, address)
            self.command(*self.INIT)
            self.set_flip(flip)
            self.set_contrast(0xCF)
            self.power(True)
        except Exception:
            self.close()
            raise

    def _write(self, data):
        os.write(self.fd, data)

    def command(self, *cmds):
        for c in cmds:
            self.write(bytes([0x00, c & 0xFF]))

    def set_contrast(self, level):
        """0..255."""
        self.command(0x81, max(0, min(255, int(level))))

    def set_invert(self, inverted):
        self.command(0xA7 if inverted else 0xA6)

    def set_flip(self, flipped):
        """Rotate 180 degrees (for a module mounted upside down)."""
        if flipped:
            self.command(0xA0, 0xC0)
        else:
            self.command(0xA1, 0xC8)

    def power(self, on):
        self.command(0xAF if on else 0xAE)

    def show(self, fb):
        for page, data in enumerate(fb.pages()):
            col = self.col_offset
            self.command(0xB0 | page, col & 0x0F, 0x10 | (col >> 4))
            for i in range(0, WIDTH, 32):
                self.write(bytes([0x40]) + bytes(data[i:i + 32]))

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
