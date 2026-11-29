import math

import pytest

import lightflicker

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _l():
    return lightflicker.LightFlicker(1.0, 0.2, 1)

CASES = [
    ("nonneg", lambda: _l().intensity(0.7) >= 0.0),
    ("range", lambda: _l().intensity(0.3) <= 1.2 + 1e-9),
    ("det", lambda: _l().intensity(0.3) == _l().intensity(0.3)),
    ("seed_diff", lambda: _l().intensity(0.3) != lightflicker.LightFlicker(1.0, 0.2, 2).intensity(0.3)),
    ("half", lambda: _l().half_life(1.0) is not None),
    ("bad_amp", lambda: _raises(lambda: lightflicker.LightFlicker(1.0, 2.0, 1))),
    ("bad_base", lambda: _raises(lambda: lightflicker.LightFlicker(0.0, 0.2, 1))),
    ("bad_t", lambda: _raises(lambda: _l().intensity(-1.0))),
    ("type", lambda: isinstance(_l().intensity(0.5), float)),
    ("avg", lambda: isinstance(_l().mean_intensity(), float)),
    ("nan", lambda: _raises(lambda: _l().intensity(float('nan')))),
    ("no_mut", lambda: _l().intensity(0.1) is not None),
    ("avg_type", lambda: isinstance(_l().mean_intensity(), float)),
    ("zero_amp", lambda: abs(lightflicker.LightFlicker(1.0, 0.0, 1).intensity(0.4) - 1.0) < 1e-9),
    ("float", lambda: isinstance(_l().half_life(0.5), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
