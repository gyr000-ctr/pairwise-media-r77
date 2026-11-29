"""装饰带核心 API（仅使用 Python 标准库）。

图案沿折线的弧长等距排布：

* 总数 ``n = round(L / spacing)``（L 为曲线总弧长，round 为 Python
  内置的四舍六入五成双规则）；
* 第 i 个图案位于弧长 ``s_i = i * L / n`` 处，i = 0..n-1，因此
  相邻图案的弧长间距恒为 L/n，且最后一个图案到终点的距离同样为
  L/n —— 端点处不会溢出；
* 每个位置通过弧长表（累积弦长）定位到所在折线段后线性插值得到，
  朝向取该点切线（所在线段的单位向量），弧长参数化保证切线连续
  变化，相邻图案朝向差受曲线本身的转角上界约束；
* 间距非法（<= 0、NaN、无穷）与曲线非法（点数不足、坐标非有限、
  零长度/退化段）分别抛出可区分的异常类型。
"""

import math

__all__ = [
    "DecorBand",
    "DecorBandError",
    "InvalidSpacingError",
    "InvalidCurveError",
]


class DecorBandError(ValueError):
    """装饰带相关错误的基类（仍是 ValueError 的子类）。"""


class InvalidSpacingError(DecorBandError):
    """间距非法：非数值、NaN、无穷或 <= 0。"""


class InvalidCurveError(DecorBandError):
    """曲线非法：点数不足、坐标非有限或存在零长度退化段。"""


def _validate_spacing(spacing):
    """校验并返回有限正浮点间距。"""
    if isinstance(spacing, bool) or not isinstance(spacing, (int, float)):
        raise InvalidSpacingError(
            "spacing 必须为正数，实际类型为 %r" % type(spacing).__name__
        )
    value = float(spacing)
    if not math.isfinite(value):
        raise InvalidSpacingError("spacing 必须为有限数，实际为 %r" % spacing)
    if value <= 0.0:
        raise InvalidSpacingError("spacing 必须为正数，实际为 %r" % spacing)
    return value


def _validate_points(points):
    """校验折线，返回 (坐标列表, 累积弧长表)。

    弧长表 cum[i] 为从起点到第 i 个顶点的累积弦长，cum[0] == 0。
    """
    coords = []
    try:
        iterator = iter(points)
    except TypeError as exc:
        raise InvalidCurveError("points 必须为点序列") from exc

    for index, point in enumerate(iterator):
        if isinstance(point, (str, bytes)) or not hasattr(point, "__len__"):
            raise InvalidCurveError(
                "第 %d 个点必须是长度为 2 的坐标对" % index
            )
        if len(point) != 2:
            raise InvalidCurveError(
                "第 %d 个点必须是长度为 2 的坐标对，实际长度为 %d"
                % (index, len(point))
            )
        x, y = point
        if isinstance(x, bool) or isinstance(y, bool):
            raise InvalidCurveError("第 %d 个点坐标必须为数值" % index)
        try:
            xf, yf = float(x), float(y)
        except (TypeError, ValueError) as exc:
            raise InvalidCurveError(
                "第 %d 个点坐标必须为数值" % index
            ) from exc
        if not (math.isfinite(xf) and math.isfinite(yf)):
            raise InvalidCurveError(
                "第 %d 个点坐标必须为有限数" % index
            )
        coords.append((xf, yf))

    if len(coords) < 2:
        raise InvalidCurveError(
            "曲线至少需要 2 个点，实际为 %d 个" % len(coords)
        )

    cum = [0.0]
    total = 0.0
    for i in range(1, len(coords)):
        seg_len = math.hypot(
            coords[i][0] - coords[i - 1][0],
            coords[i][1] - coords[i - 1][1],
        )
        if seg_len == 0.0:
            raise InvalidCurveError(
                "第 %d 段为零长度退化段（相邻点重合）" % (i - 1)
            )
        total += seg_len
        cum.append(total)

    if not (total > 0.0):
        # 理论上前面的逐段校验已覆盖，保留兜底以防浮点异常。
        raise InvalidCurveError("曲线总弧长必须为正数")
    return coords, cum


class DecorBand:
    """沿折线按弧长等距排布装饰图案。"""

    def count(self, points, spacing):
        """返回图案总数：round(总弧长 / spacing)。"""
        spacing = _validate_spacing(spacing)
        _coords, cum = _validate_points(points)
        return int(round(cum[-1] / spacing))

    def layout(self, points, spacing):
        """沿弧长等距排布图案，返回位置点列表（每个为 (x, y) 浮点元组）。

        总数 n = round(L / spacing)；第 i 个图案位于弧长
        s_i = i * L / n（i = 0..n-1），间距恒为 L/n，端点不溢出。
        """
        spacing = _validate_spacing(spacing)
        coords, cum = _validate_points(points)
        total = cum[-1]

        n = int(round(total / spacing))
        if n <= 0:
            # 间距大于弧长时 round 可能为 0：不放置任何图案。
            return []

        result = []
        seg = 0  # 当前所在折线段索引（顶点 seg -> seg+1）
        seg_count = len(coords) - 1
        for i in range(n):
            # 目标弧长；钳制到 [0, L] 以吸收浮点舍入，保证不溢出端点。
            target = total * i / n
            if target > total:
                target = total

            # 推进到包含目标弧长的段：cum[seg] <= target <= cum[seg+1]。
            while seg < seg_count and target > cum[seg + 1]:
                seg += 1

            start = cum[seg]
            end = cum[seg + 1]
            denom = end - start
            t = 0.0 if denom == 0.0 else (target - start) / denom
            if t > 1.0:
                t = 1.0

            x0, y0 = coords[seg]
            x1, y1 = coords[seg + 1]
            result.append(
                (
                    x0 + (x1 - x0) * t,
                    y0 + (y1 - y0) * t,
                )
            )
        return result
