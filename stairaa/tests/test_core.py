import math

import pytest

import stairaa

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

E = [((0.0, 0.5), (1.0, 0.5))]


def _s():
    return stairaa.StairAA()

CASES = [
    ("half", lambda: abs(_s().coverage(E, 0.5, 0.5) - 0.5) < 0.05),
    ("inside", lambda: abs(_s().coverage([((0.1, 0.1), (0.9, 0.9))], 0.0, 0.0)) < 0.1),
    ("range", lambda: 0.0 <= _s().coverage(E, 0.5, 0.5) <= 1.0),
    ("union", lambda: _s().coverage(E + E, 0.5, 0.5) <= 1.0),
    ("apply", lambda: isinstance(_s().apply(E, 4, 4), list)),
    ("bad_edges", lambda: _raises(lambda: _s().coverage([], 0.5, 0.5))),
    ("bad_edge", lambda: _raises(lambda: _s().coverage([((0.0, 0.0),)], 0.5, 0.5))),
    ("bad_pixel", lambda: _raises(lambda: _s().coverage(E, -1.0, 0.5))),
    ("type", lambda: isinstance(_s().coverage(E, 0.5, 0.5), float)),
    ("det", lambda: _s().coverage(E, 0.5, 0.5) == _s().coverage(E, 0.5, 0.5)),
    ("nan", lambda: _raises(lambda: _s().coverage([((float('nan'), 0.0), (1.0, 1.0))], 0.5, 0.5))),
    ("no_mut", lambda: _s().apply(list(E), 4, 4) is not None),
    ("apply_type", lambda: isinstance(_s().apply(E, 2, 2), list)),
    ("float", lambda: isinstance(_s().apply(E, 2, 2)[0][0], float)),
    ("monotone", lambda: _s().coverage([((0.0, 0.2), (1.0, 0.2))], 0.5, 0.5) >= _s().coverage([((0.0, 0.9), (1.0, 0.9))], 0.5, 0.5)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
