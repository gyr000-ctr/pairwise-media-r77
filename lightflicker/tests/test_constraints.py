import math
import time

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


# ---------------------------------------------------------------------------
# 题面约束的强化验证
# ---------------------------------------------------------------------------

def test_always_nonneg_over_dense_grid():
    """任意相位、任意幅度下强度始终 >= 0。"""
    for seed in range(25):
        for amp in (0.0, 0.3, 0.7, 1.0):
            flick = lightflicker.LightFlicker(1.0, amp, seed)
            for i in range(400):
                t = i * 0.017
                assert flick.intensity(t) >= 0.0


def test_clamp_continuity():
    """钳制后仍连续：相邻采样点差值有界，无跳变。"""
    flick = lightflicker.LightFlicker(1.0, 1.0, 7)
    step = 1e-4
    prev = flick.intensity(0.0)
    for i in range(1, 20000):
        cur = flick.intensity(i * step)
        # 最陡分量频率 <= 12 Hz，导数上界 ~ 2*pi*12*base*(1+amp) < 200。
        assert abs(cur - prev) <= 200.0 * step + 1e-12
        prev = cur


def test_upper_bound():
    """强度上界为 base * (1 + amp)。"""
    for seed in range(10):
        for amp in (0.0, 0.5, 1.0):
            flick = lightflicker.LightFlicker(1.0, amp, seed)
            for i in range(500):
                assert flick.intensity(i * 0.031) <= 1.0 * (1.0 + amp) + 1e-12


def test_half_life_exact():
    """半衰期精确：E(t + hl) / E(t) == 0.5，误差 <= 1e-9。"""
    hl = 2.5
    flick = lightflicker.LightFlicker(1.0, 0.0, 3)  # amp=0 只留下包络
    flick.half_life(hl)
    for t in (0.0, 0.1, 1.0, 3.7, 10.0):
        ratio = flick.intensity(t + hl) / flick.intensity(t)
        assert abs(ratio - 0.5) <= 1e-9
    # 经过 n 个半衰期后仍精确
    assert abs(flick.intensity(5 * hl) / flick.intensity(0.0) - 2.0 ** -5) <= 1e-9


def test_half_life_getter_float():
    flick = _l()
    assert flick.half_life() == math.inf
    assert isinstance(flick.half_life(1.0), float)
    assert flick.half_life() == 1.0


def test_half_life_validation():
    flick = _l()
    assert _raises(lambda: flick.half_life(0.0), ValueError)
    assert _raises(lambda: flick.half_life(-1.0), ValueError)
    assert _raises(lambda: flick.half_life(float("nan")), ValueError)
    assert _raises(lambda: flick.half_life(float("-inf")), ValueError)


def test_seed_reproducible():
    for seed in (0, 1, 2, "abc", b"xyz"):
        a = lightflicker.LightFlicker(2.0, 0.6, seed)
        b = lightflicker.LightFlicker(2.0, 0.6, seed)
        for i in range(100):
            assert a.intensity(i * 0.05) == b.intensity(i * 0.05)
    # 不同种子应产生不同波形
    a = lightflicker.LightFlicker(1.0, 0.5, 11)
    b = lightflicker.LightFlicker(1.0, 0.5, 12)
    assert any(a.intensity(i * 0.05) != b.intensity(i * 0.05) for i in range(100))


def test_mean_intensity_matches_nominal():
    """平均强度等于标称值（<=1%）：在整数个周期上做数值平均。"""
    base = 3.7
    flick = lightflicker.LightFlicker(base, 0.9, 5)
    n = 20000
    period = 2.0  # 所有分量周期均为 1/f 的整数倍，2s 为公共整周期
    total = 0.0
    for i in range(n):
        total += flick.intensity(i * period / n)
    mean = total / n
    assert abs(mean - base) <= 0.01 * base
    assert flick.mean_intensity() == pytest.approx(base, rel=1e-12)


def test_performance_100k():
    """10 万次求值不超过 200 ms。"""
    flick = lightflicker.LightFlicker(1.0, 0.5, 42)
    flick.half_life(5.0)
    start = time.perf_counter()
    acc = 0.0
    for i in range(100000):
        acc += flick.intensity(i * 1e-4)
    elapsed = time.perf_counter() - start
    assert acc >= 0.0
    assert elapsed <= 0.200, "100k evaluations took %.4f s" % elapsed


def test_amplitude_errors_distinguishable():
    """非法幅度可区分报错。"""
    with pytest.raises(lightflicker.NegativeAmplitudeError):
        lightflicker.LightFlicker(1.0, -0.1, 1)
    with pytest.raises(lightflicker.AmplitudeTooLargeError):
        lightflicker.LightFlicker(1.0, 1.5, 1)
    with pytest.raises(lightflicker.NonFiniteAmplitudeError):
        lightflicker.LightFlicker(1.0, float("nan"), 1)
    with pytest.raises(lightflicker.NonFiniteAmplitudeError):
        lightflicker.LightFlicker(1.0, float("inf"), 1)
    # 均为 InvalidAmplitudeError 与 ValueError 的子类
    for exc in (
        lightflicker.NegativeAmplitudeError,
        lightflicker.AmplitudeTooLargeError,
        lightflicker.NonFiniteAmplitudeError,
    ):
        assert issubclass(exc, lightflicker.InvalidAmplitudeError)
        assert issubclass(exc, ValueError)


def test_invalid_base_and_time():
    for bad in (0.0, -1.0, float("nan"), float("inf"), True, "x"):
        assert _raises(lambda b=bad: lightflicker.LightFlicker(b, 0.2, 1), ValueError)
    flick = _l()
    for bad in (-1.0, float("nan"), float("inf"), float("-inf"), True):
        assert _raises(lambda b=bad: flick.intensity(b), ValueError)


def test_zero_amplitude_constant():
    flick = lightflicker.LightFlicker(2.0, 0.0, 9)
    for i in range(100):
        assert abs(flick.intensity(i * 0.13) - 2.0) <= 1e-12
