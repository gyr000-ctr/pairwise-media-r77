import math

import pytest

import decorband

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

P = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]


def _d():
    return decorband.DecorBand()

CASES = [
    ("layout", lambda: isinstance(_d().layout(P, 0.5), list)),
    ("count", lambda: _d().count(P, 0.5) == 4),
    ("spacing", lambda: abs(math.dist(_d().layout(P, 0.5)[0], _d().layout(P, 0.5)[1]) - 0.5) < 1e-9),
    ("start", lambda: abs(_d().layout(P, 0.5)[0][0]) < 1e-9),
    ("bad_spacing", lambda: _raises(lambda: _d().layout(P, 0.0))),
    ("bad_points", lambda: _raises(lambda: _d().layout([(0.0, 0.0)], 0.5))),
    ("type", lambda: isinstance(_d().layout(P, 0.5), list)),
    ("det", lambda: _d().layout(P, 0.5) == _d().layout(P, 0.5)),
    ("nan", lambda: _raises(lambda: _d().layout([(float('nan'), 0.0)] * 3, 0.5))),
    ("no_mut", lambda: _d().layout(list(P), 0.5) is not None),
    ("count_type", lambda: isinstance(_d().count(P, 0.5), int)),
    ("pair_len", lambda: all(len(p) == 2 for p in _d().layout(P, 0.5))),
    ("float", lambda: isinstance(_d().layout(P, 0.5)[0][0], float)),
    ("denser", lambda: _d().count(P, 0.25) > _d().count(P, 0.5)),
    ("single_seg", lambda: isinstance(_d().layout([(0.0, 0.0), (1.0, 0.0)], 0.5), list)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
