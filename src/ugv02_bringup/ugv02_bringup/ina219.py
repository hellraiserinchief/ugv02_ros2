"""Minimal INA219 reader over Linux i2c-dev (no smbus dependency).

Python 3.6 compatible, no ROS imports. Current is computed from the shunt
voltage and the shunt resistor value, so the calibration register is unused.
"""

import fcntl
import io
import os
import struct

I2C_SLAVE = 0x0703

REG_CONFIG = 0x00
REG_SHUNT_VOLTAGE = 0x01
REG_BUS_VOLTAGE = 0x02

# BRNG=32 V, PGA=/8 (+-320 mV), BADC=SADC=12-bit, mode=shunt+bus continuous.
CONFIG_32V_320MV = 0x399F
CONFIG_RESET = 0x8000

BUS_LSB_V = 0.004
SHUNT_LSB_V = 0.00001


def decode_bus_voltage(raw):
    """Bus voltage register -> (volts, conversion_ready, overflow)."""
    return (raw >> 3) * BUS_LSB_V, bool(raw & 0x2), bool(raw & 0x1)


def decode_shunt_voltage(raw):
    """Shunt voltage register (two's complement) -> volts."""
    if raw & 0x8000:
        raw -= 0x10000
    return raw * SHUNT_LSB_V


class Ina219(object):

    def __init__(self, bus=1, address=0x40, shunt_ohms=0.1, dev=None):
        if shunt_ohms <= 0:
            raise ValueError('shunt_ohms must be > 0')
        self.bus = bus
        self.address = address
        self.shunt_ohms = float(shunt_ohms)
        self._dev = dev

    def open(self):
        if self._dev is None:
            fd = os.open('/dev/i2c-%d' % self.bus, os.O_RDWR)
            try:
                fcntl.ioctl(fd, I2C_SLAVE, self.address)
            except OSError:
                os.close(fd)
                raise
            self._dev = io.FileIO(fd, 'r+b', closefd=True)
        try:
            self.write_register(REG_CONFIG, CONFIG_32V_320MV)
        except (OSError, IOError):
            self.close()
            raise
        return self

    def close(self):
        if self._dev is not None:
            try:
                self._dev.close()
            finally:
                self._dev = None

    def write_register(self, reg, value):
        self._dev.write(struct.pack('>BH', reg, value & 0xFFFF))

    def read_register(self, reg):
        self._dev.write(struct.pack('>B', reg))
        data = self._dev.read(2)
        if data is None or len(data) != 2:
            raise IOError('short read from INA219 register 0x%02x' % reg)
        return struct.unpack('>H', data)[0]

    def read(self):
        """Return dict: voltage (V, load side), current (A), power (W), overflow."""
        bus_v, _ready, overflow = decode_bus_voltage(self.read_register(REG_BUS_VOLTAGE))
        shunt_v = decode_shunt_voltage(self.read_register(REG_SHUNT_VOLTAGE))
        current = shunt_v / self.shunt_ohms
        return {
            'voltage': bus_v,
            'shunt_voltage': shunt_v,
            'current': current,
            'power': bus_v * current,
            'overflow': overflow,
        }
