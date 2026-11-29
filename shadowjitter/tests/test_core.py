import math

import pytest

import shadowjitter

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _s():
    return shadowjitter.ShadowJitter(2)

CASES = [
    ("offset", lambda: len(_s().offset(3, 4, 1)) == 2),
    ("range", lambda: all(0.0 <= c < 1.0 for c in _s().offset(3, 4, 1))),
    ("det", lambda: _s().offset(3, 4, 1) == _s().offset(3, 4, 1)),
    ("frame_diff", lambda: _s().offset(3, 4, 1) != _s().offset(3, 4, 2)),
    ("pixel_diff", lambda: _s().offset(3, 4, 1) != _s().offset(4, 3, 1)),
    ("sequence", lambda: len(_s().sequence(8)) == 8),
    ("bad_base", lambda: _raises(lambda: shadowjitter.ShadowJitter(1))),
    ("bad_frame", lambda: _raises(lambda: _s().offset(3, 4, -1))),
    ("type", lambda: isinstance(_s().offset(0, 0, 0), tuple)),
    ("seq_type", lambda: isinstance(_s().sequence(4), list)),
    ("nan", lambda: _raises(lambda: _s().offset(float('nan'), 0, 0))),
    ("no_mut", lambda: _s().offset(1, 1, 1) is not None),
    ("seq_range", lambda: all(0.0 <= c < 1.0 for p in _s().sequence(8) for c in p)),
    ("bounded", lambda: len(_s().sequence(1000)) == 1000),
    ("float", lambda: isinstance(_s().offset(1, 1, 1)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
