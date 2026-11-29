import math

import pytest

import fogdepth

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _f():
    return fogdepth.FogDepth(0.1, 0.5)

CASES = [
    ("zero", lambda: abs(_f().transmittance(0.0, 0.0) - 1.0) < 1e-12),
    ("far", lambda: _f().transmittance(1000.0, 0.0) < 1e-6),
    ("monotone", lambda: _f().transmittance(10.0, 0.0) >= _f().transmittance(20.0, 0.0)),
    ("range", lambda: 0.0 <= _f().transmittance(5.0, 1.0) <= 1.0),
    ("apply", lambda: isinstance(_f().apply((0.5, 0.5, 0.5), 10.0, 0.0), tuple)),
    ("bad_density", lambda: _raises(lambda: fogdepth.FogDepth(0.0, 0.5))),
    ("bad_falloff", lambda: _raises(lambda: fogdepth.FogDepth(0.1, -1.0))),
    ("bad_d", lambda: _raises(lambda: _f().transmittance(-1.0, 0.0))),
    ("type", lambda: isinstance(_f().transmittance(3.0, 0.0), float)),
    ("det", lambda: _f().transmittance(3.0, 0.0) == _f().transmittance(3.0, 0.0)),
    ("nan", lambda: _raises(lambda: _f().transmittance(float('nan'), 0.0))),
    ("no_mut", lambda: _f().apply((0.2, 0.2, 0.2), 5.0, 0.0) is not None),
    ("height", lambda: _f().transmittance(10.0, 100.0) >= _f().transmittance(10.0, 0.0)),
    ("apply_type", lambda: isinstance(_f().apply((0.1, 0.1, 0.1), 1.0, 0.0), tuple)),
    ("float", lambda: isinstance(_f().transmittance(1.0, 1.0), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
