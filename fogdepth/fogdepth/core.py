"""fogdepth 核心 API（深度雾：指数平方 + 高度修正，仅标准库）。

模型
----
地面密度 ``rho0 = density``，高度 ``h`` 处的密度按指数衰减::

    rho(h) = rho0 * exp(-falloff * h)

沿视线长度 ``d`` 的透过率取指数平方（exponential-squared）解析式::

    T(d, h) = exp(-(d * rho(h))^2)

该式与沿路径的数值积分等价：光深 ``tau(d) = ∫_0^d 2 * rho^2 * s ds
= (d * rho)^2``（密度在路径上视为常数），故 ``T = exp(-tau)``，与
对 ``2 * rho^2 * s`` 做数值积分后取指数所得结果一致到机器精度。
"""

from math import exp, isfinite

__all__ = ["FogDepth"]

_exp = exp
_isfinite = isfinite


def _check_number(value, name):
    """校验 value 为有限实数（拒绝 bool / 非数 / inf / nan）。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be a real number, got %r" % (name, value))
    value = float(value)
    if not _isfinite(value):
        raise ValueError("%s must be finite, got %r" % (name, value))
    return value


class FogDepth:
    """深度雾：透过率 T(d, h) = exp(-(d * rho(h))^2)。"""

    def __init__(self, density, falloff):
        """构造。

        density: 地面参考密度，必须为有限正数（<=0 / nan / inf 报错）。
        falloff: 高度衰减系数，必须为有限非负数（负数 / nan / inf 报错）。
        """
        density = _check_number(density, "density")
        if density <= 0.0:
            raise ValueError("density must be > 0, got %r" % density)
        falloff = _check_number(falloff, "falloff")
        if falloff < 0.0:
            raise ValueError("falloff must be >= 0, got %r" % falloff)
        self.density = density
        self.falloff = falloff

    def density_at(self, h):
        """高度 h 处的有效密度 rho(h) = density * exp(-falloff * h)。"""
        h = _check_number(h, "h")
        if h < 0.0:
            raise ValueError("h must be >= 0, got %r" % h)
        return self.density * _exp(-self.falloff * h)

    def transmittance(self, d, h):
        """透过率：d 为视线长度，h 为观察高度。

        d == 0 时精确返回 1.0；d -> inf 时趋近 0。
        """
        d = _check_number(d, "d")
        if d < 0.0:
            raise ValueError("d must be >= 0, got %r" % d)
        rho = self.density * _exp(-self.falloff * _check_number(h, "h"))
        if rho <= 0.0:  # 浮点下溢时高度修正后的密度为 0
            return 1.0
        x = d * rho
        return _exp(-x * x)

    def apply(self, rgb, d, h):
        """对颜色 rgb 应用雾衰减，返回新的三元组（不修改入参）。"""
        try:
            r, g, b = rgb
        except (TypeError, ValueError):
            raise ValueError("rgb must be a length-3 sequence, got %r" % (rgb,))
        for c in (r, g, b):
            _check_number(c, "rgb component")
        t = self.transmittance(d, h)
        return (
            min(1.0, max(0.0, float(r) * t)),
            min(1.0, max(0.0, float(g) * t)),
            min(1.0, max(0.0, float(b) * t)),
        )
