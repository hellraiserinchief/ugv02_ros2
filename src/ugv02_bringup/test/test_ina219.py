import struct

import pytest

from ugv02_bringup import ina219


class FakeI2c(object):
    """Mimics i2c-dev semantics: a 1-byte write sets the register pointer."""

    def __init__(self, regs):
        self.regs = dict(regs)
        self.ptr = 0
        self.writes = []

    def write(self, data):
        self.writes.append(bytes(data))
        self.ptr = data[0]
        if len(data) == 3:
            self.regs[data[0]] = struct.unpack('>H', data[1:])[0]
        return len(data)

    def read(self, n):
        return struct.pack('>H', self.regs.get(self.ptr, 0))[:n]

    def close(self):
        pass


def test_decode_bus_voltage():
    v, ready, ovf = ina219.decode_bus_voltage((3300 << 3) | 0x2)   # 3300 * 4 mV
    assert v == pytest.approx(13.2) and ready and not ovf
    assert ina219.decode_bus_voltage(0x1)[2] is True


def test_decode_shunt_voltage_signed():
    assert ina219.decode_shunt_voltage(1000) == pytest.approx(0.01)
    assert ina219.decode_shunt_voltage(0x10000 - 1000) == pytest.approx(-0.01)


def test_open_writes_config_and_read():
    dev = FakeI2c({ina219.REG_BUS_VOLTAGE: (3200 << 3) | 0x2,     # 12.8 V
                   ina219.REG_SHUNT_VOLTAGE: 5000})              # 50 mV
    s = ina219.Ina219(bus=1, address=0x40, shunt_ohms=0.1, dev=dev).open()
    assert dev.regs[ina219.REG_CONFIG] == ina219.CONFIG_32V_320MV
    r = s.read()
    assert r['voltage'] == pytest.approx(12.8)
    assert r['current'] == pytest.approx(0.5)
    assert r['power'] == pytest.approx(6.4)
    assert r['overflow'] is False


def test_short_read_raises():
    class Short(FakeI2c):
        def read(self, n):
            return b'\x00'
    s = ina219.Ina219(dev=Short({})).open()
    with pytest.raises(IOError):
        s.read()


def test_bad_shunt():
    with pytest.raises(ValueError):
        ina219.Ina219(shunt_ohms=0)
