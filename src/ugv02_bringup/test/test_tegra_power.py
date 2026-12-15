import os

import pytest

from ugv02_bringup import tegra_power as tp


def _w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(text + '\n')


@pytest.fixture
def fake_sysfs(tmp_path):
    ina = tmp_path / 'ina3221x'
    dev = str(ina / '0-0041' / 'iio:device1')
    for ch, (name, mv, ma, mw) in enumerate([('VDD_IN', 19024, 312, 5935),
                                            ('VDD_SYS_CPU', 1001, 120, 120),
                                            ('VDD_SYS_DDR', 1100, 200, 220)]):
        _w(os.path.join(dev, 'rail_name_%d' % ch), name)
        _w(os.path.join(dev, 'in_voltage%d_input' % ch), str(mv))
        _w(os.path.join(dev, 'in_current%d_input' % ch), str(ma))
        _w(os.path.join(dev, 'in_power%d_input' % ch), str(mw))
    dev2 = str(ina / '0-0040' / 'iio:device0')
    _w(os.path.join(dev2, 'rail_name_0'), 'VDD_SYS_GPU')
    _w(os.path.join(dev2, 'in_voltage0_input'), '1000')
    _w(os.path.join(dev2, 'in_current0_input'), 'garbage')     # unreadable value
    _w(os.path.join(dev2, 'in_power0_input'), '0')
    _w(os.path.join(dev2, 'rail_name_1'), 'NC')               # not connected
    # rail_name_2 missing entirely
    th = tmp_path / 'thermal'
    for i, (name, mc) in enumerate([('BCPU-therm', 41500), ('GPU-therm', 38000),
                                    ('PMIC-Die', 100000)]):
        _w(str(th / ('thermal_zone%d' % i) / 'type'), name)
        _w(str(th / ('thermal_zone%d' % i) / 'temp'), str(mc))
    _w(str(th / 'thermal_zone9' / 'type'), 'broken')           # no temp file
    return str(ina), str(th)


def test_discover_skips_nc_and_missing(fake_sysfs):
    ina, _ = fake_sysfs
    names = [r.name for r in tp.discover_rails(ina)]
    assert names == ['VDD_SYS_GPU', 'VDD_IN', 'VDD_SYS_CPU', 'VDD_SYS_DDR']


def test_read_rails_units_and_bad_values(fake_sysfs):
    ina, _ = fake_sysfs
    readings = {n: (v, a, w) for n, v, a, w in tp.read_rails(tp.discover_rails(ina))}
    assert 'VDD_SYS_GPU' not in readings                       # garbage current skipped
    v, a, w = readings['VDD_IN']
    assert v == pytest.approx(19.024) and a == pytest.approx(0.312) and w == pytest.approx(5.935)


def test_discover_empty_root(tmp_path):
    assert tp.discover_rails(str(tmp_path / 'nope')) == []


def test_read_thermal(fake_sysfs):
    _, th = fake_sysfs
    assert tp.read_thermal(th) == [('BCPU-therm', 41.5), ('GPU-therm', 38.0),
                                   ('PMIC-Die', 100.0)]


def test_thermal_level_ignores_zones():
    r = [('BCPU-therm', 41.5), ('GPU-therm', 38.0), ('PMIC-Die', 100.0)]
    assert tp.thermal_level(r, 80, 90, ignore=('PMIC-Die',)) == (0, 'BCPU-therm', 41.5)
    assert tp.thermal_level(r, 80, 90)[0] == 2
    assert tp.thermal_level([('GPU-therm', 85.0)], 80, 90)[0] == 1
    assert tp.thermal_level([], 80, 90) == (0, None, None)
    assert tp.thermal_level(r, 80, 90, ignore=('BCPU-therm', 'GPU-therm', 'PMIC-Die')) \
        == (0, None, None)
