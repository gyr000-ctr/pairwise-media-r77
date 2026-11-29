"""lightflicker 核心 API（仅标准库）。

强度模型
--------
``intensity(t) = base * (1 + amp * S(t)) * E(t)``

* ``S(t)`` 为若干正弦分量的加权和（权重非负且归一化，故
  ``S(t) ∈ [-1, 1]``，且各分量频率为整数，整周期上的均值为 0）；
* ``E(t)`` 为幅度包络；未设置半衰期时恒为 1，设置后为
  ``2 ** (-t / half_life)``，即每经过 ``half_life`` 正好衰减一半；
* ``amp`` 为相对幅度（``0 <= amp <= 1``），因此 ``1 + amp * S(t) >= 0``，
  强度天然非负；末尾仍执行 ``max(0, ·)`` 作为浮点意义上的保险钳制。
  钳制函数 ``max(0, ·)`` 连续，不会在边界处产生跳变。

同一种子生成同一条正弦分量参数，因而结果可复现。
"""

import math
import random

__all__ = [
    "LightFlicker",
    "LightFlickerError",
    "InvalidBaseError",
    "InvalidSeedError",
    "InvalidAmplitudeError",
    "NegativeAmplitudeError",
    "AmplitudeTooLargeError",
    "NonFiniteAmplitudeError",
    "InvalidHalfLifeError",
    "InvalidTimeError",
]

_INF = float("inf")
_LN2 = math.log(2.0)

# 分量数量：足够体现“多频”，同时保证 10 万次求值的性能预算。
_N_COMPONENTS = 4
# 整数频率集合（Hz），保证任意整数秒区间内正弦分量均值为 0。
_FREQ_POOL = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12)


class LightFlickerError(ValueError):
    """lightflicker 的参数错误基类（继承 ValueError，便于统一捕获）。"""


class InvalidBaseError(LightFlickerError):
    """标称强度 base 非法（必须为有限正数）。"""


class InvalidSeedError(LightFlickerError):
    """随机种子非法（必须可复现且非空）。"""


class InvalidAmplitudeError(LightFlickerError):
    """幅度 amp 非法。"""


class NegativeAmplitudeError(InvalidAmplitudeError):
    """幅度为负。"""


class AmplitudeTooLargeError(InvalidAmplitudeError):
    """幅度超过上限（相对幅度不得超过 1，否则无法保证非负）。"""


class NonFiniteAmplitudeError(InvalidAmplitudeError):
    """幅度为 NaN 或无穷。"""


class InvalidHalfLifeError(LightFlickerError):
    """半衰期非法（必须为有限正数）。"""


class InvalidTimeError(LightFlickerError):
    """时间 t 非法（必须为有限且 >= 0 的实数）。"""


def _validate_base(base):
    if isinstance(base, bool):
        raise InvalidBaseError("base 必须是实数，不能是布尔值")
    try:
        value = float(base)
    except (TypeError, ValueError):
        raise InvalidBaseError("base 必须是实数") from None
    if not math.isfinite(value):
        raise InvalidBaseError("base 必须是有限数，得到 %r" % (base,))
    if value <= 0.0:
        raise InvalidBaseError("base 必须为正数（标称强度），得到 %r" % (base,))
    return value


def _validate_amp(amp):
    if isinstance(amp, bool):
        raise InvalidAmplitudeError("amp 必须是实数，不能是布尔值")
    try:
        value = float(amp)
    except (TypeError, ValueError):
        raise InvalidAmplitudeError("amp 必须是实数") from None
    if not math.isfinite(value):
        raise NonFiniteAmplitudeError("amp 必须是有限数，得到 %r" % (amp,))
    if value < 0.0:
        raise NegativeAmplitudeError("amp 不能为负，得到 %r" % (amp,))
    if value > 1.0:
        raise AmplitudeTooLargeError(
            "相对幅度 amp 必须位于 [0, 1]，得到 %r" % (amp,)
        )
    return value


def _validate_seed(seed):
    if seed is None:
        raise InvalidSeedError("seed 不能为 None，否则无法复现")
    if not isinstance(seed, (int, float, str, bytes, bytearray)):
        raise InvalidSeedError("seed 必须是 int/float/str/bytes，得到 %r" % (type(seed),))
    try:
        random.Random(seed)
    except (TypeError, ValueError):
        raise InvalidSeedError("seed 不可用：%r" % (seed,)) from None
    return seed


class LightFlicker:
    """多频正弦叠加 + 指数幅度包络的灯光闪烁模型。"""

    def __init__(self, base, amp, seed):
        """构造。

        :param base: 标称强度，有限正数。
        :param amp: 相对幅度，范围 ``[0, 1]``。
        :param seed: 随机种子，相同种子得到完全相同的结果。
        """
        self._base = _validate_base(base)
        self._amp = _validate_amp(amp)
        self._seed = _validate_seed(seed)

        # 半衰期默认无穷大，即包络恒为 1（无衰减）。
        self._half_life = _INF

        rng = random.Random(seed)

        # 从频率池中无放回抽取 _N_COMPONENTS 个整数频率并排序，
        # 保证参数只由种子决定且各分量频率互不相同。
        count = min(_N_COMPONENTS, len(_FREQ_POOL))
        freqs = sorted(rng.sample(_FREQ_POOL, count))

        # 非负随机权重，归一化后 sum(weights) == 1，从而 S(t) ∈ [-1, 1]。
        weights = [rng.uniform(0.5, 1.5) for _ in freqs]
        total = math.fsum(weights)
        weights = [w / total for w in weights]

        phases = [rng.uniform(0.0, 2.0 * math.pi) for _ in freqs]

        # 预计算角频率，避免每次求值重复乘法；以元组保存便于快速迭代。
        self._terms = tuple(
            (2.0 * math.pi * float(f), phase, weight)
            for f, phase, weight in zip(freqs, phases, weights)
        )

    # ------------------------------------------------------------------
    def half_life(self, hl=None):
        """设置（并返回）包络半衰期。

        * ``hl`` 为有限正数时，包络为 ``2 ** (-t / hl)``，每经过 ``hl``
          秒幅度精确减半；
        * ``hl`` 为 ``None`` 或 ``inf`` 时取消衰减（包络恒为 1）。

        不传参数时仅查询当前半衰期。
        """
        if hl is None:
            return self._half_life
        if isinstance(hl, bool):
            raise InvalidHalfLifeError("half_life 必须是实数，不能是布尔值")
        try:
            value = float(hl)
        except (TypeError, ValueError):
            raise InvalidHalfLifeError("half_life 必须是实数") from None
        if not math.isfinite(value):
            # 允许显式传入 +inf 表示永不衰减（None 已在上面处理）。
            if value == _INF:
                self._half_life = _INF
                return self._half_life
            raise InvalidHalfLifeError(
                "half_life 必须是有限正数，得到 %r" % (hl,)
            )
        if value <= 0.0:
            raise InvalidHalfLifeError(
                "half_life 必须为正数，得到 %r" % (hl,)
            )
        self._half_life = value
        return self._half_life

    # ------------------------------------------------------------------
    def _envelope(self, t):
        """包络值。"""
        if self._half_life == _INF:
            return 1.0
        return 2.0 ** (-t / self._half_life)

    def intensity(self, t):
        """返回 t 时刻的强度（float，始终 >= 0）。

        :param t: 时间，有限且 >= 0 的实数，单位与半衰期一致。
        """
        if isinstance(t, bool):
            raise InvalidTimeError("时间 t 必须是实数，不能是布尔值")
        try:
            tt = float(t)
        except (TypeError, ValueError):
            raise InvalidTimeError("时间 t 必须是实数") from None
        # NaN / 负数 / +inf 都无法通过下面的链式比较。
        if not (0.0 <= tt < _INF):
            raise InvalidTimeError(
                "时间 t 必须是有限且 >= 0 的实数，得到 %r" % (t,)
            )

        sin = math.sin
        s = 0.0
        for omega, phase, weight in self._terms:
            s += weight * sin(omega * tt + phase)

        value = self._base * (1.0 + self._amp * s)
        value *= self._envelope(tt)

        # 保险钳制：max(0, ·) 连续，保证任何浮点误差下强度非负。
        if value < 0.0:
            return 0.0
        return value

    # ------------------------------------------------------------------
    def mean_intensity(self):
        """返回平均强度（标称值）。

        各正弦分量频率为整数且在整周期上均值为 0，权重归一化后
        ``E[S(t)] = 0``，因此未衰减时长时间平均强度恰为 ``base``。
        """
        return self._base
