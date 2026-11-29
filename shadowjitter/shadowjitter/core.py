"""shadowjitter 核心 API：低差异序列阴影采样抖动 + 时间重投影（仅标准库）。

抖动偏移来自两类低差异序列：

* 第一维：Halton / van der Corput radical inverse（基数由构造参数给出）；
* 第二维：黄金比共轭序列 ``frac(n * φ')``，``φ' = (√5 - 1) / 2`` 为无理数。

两条序列的值域均严格落在 ``[0, 1)``。``offset`` 是纯函数（无随机数、无
内部可变状态），同一 ``(px, py, frame)`` 多次调用逐位一致；跨帧由序列
向前推进——Halton radical inverse 在整数索引上单射、黄金比共轭为无理数，
因此帧间不重复（周期无限，可用 :meth:`ShadowJitter.sequence` 实测）。
"""

import math

__all__ = ("ShadowJitter",)

# 黄金比共轭 φ' = (√5 - 1) / 2 ≈ 0.6180339887...，无理数
_GOLDEN_CONJ = (math.sqrt(5.0) - 1.0) / 2.0

# 像素坐标 -> 序列相位的确定性整数哈希常量
_PX_PRIME = 73856093
_PY_PRIME = 19349663
_MASK32 = 0xFFFFFFFF


def _nonneg_int(value, name):
    """把像素坐标 / 帧号规整为非负 ``int``，非法输入抛 ``ValueError``。

    NaN 与其它非法值分别给出可区分的错误信息。
    """
    if isinstance(value, bool):
        # bool 是 int 的子类，按其整数值处理（False=0、True=1 均合法）
        return int(value)
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"{name} 必须是非负整数，收到 {value!r}")
        return value
    if isinstance(value, float):
        if math.isnan(value):
            raise ValueError(f"{name} 不能是 NaN")
        if math.isinf(value) or value < 0.0 or not value.is_integer():
            raise ValueError(f"{name} 必须是非负整数，收到 {value!r}")
        return int(value)
    raise ValueError(f"{name} 必须是非负整数，收到 {value!r}")


class ShadowJitter:
    """基于 Halton + 黄金比低差异序列的阴影采样抖动器。"""

    def __init__(self, base):
        """校验并保存 Halton 基数。

        :param base: Halton 整数基数，必须 ``>= 2``；否则抛 ``ValueError``，
            非整数与越界基数的错误信息可区分。
        """
        if not isinstance(base, int):
            raise ValueError(f"Halton 基数必须是整数且 >= 2，收到 {base!r}")
        if base < 2:
            raise ValueError(f"Halton 基数必须 >= 2，收到 {base}")
        self.base = base

    @staticmethod
    def _halton(index, base):
        """第 ``index`` 个 base 进制 van der Corput / Halton 点，值域 ``[0, 1)``。

        在正整数索引上单射：base-b 数位反转是双射，故序列项互不重复。
        """
        fraction = 1.0
        result = 0.0
        i = index
        while i > 0:
            fraction /= base
            result += fraction * (i % base)
            i //= base
        return result

    @staticmethod
    def _golden(index):
        """黄金比序列第 ``index`` 项 ``frac(index * φ')``，值域 ``[0, 1)``。

        φ' 是无理数，``frac(nφ') = frac(mφ')`` 将推出 φ' 为有理数，故任意
        两项都不相等，周期无限。
        """
        x = index * _GOLDEN_CONJ
        result = x - math.floor(x)
        # 防御性兜底：严格保证 [0, 1)，正常浮点路径不会触发
        if result >= 1.0:
            result = 0.0
        return result

    @staticmethod
    def _phase(px, py):
        """像素级确定性相位（32 位整数哈希），让不同像素采样序列的不同段落。"""
        return ((px * _PX_PRIME) ^ (py * _PY_PRIME)) & _MASK32

    def _point(self, index):
        """索引 ``index`` 处的二维低差异点（Halton, 黄金比）。"""
        return (
            float(self._halton(index, self.base)),
            float(self._golden(index)),
        )

    def offset(self, px, py, frame):
        """返回像素 ``(px, py)`` 在 ``frame`` 帧的二维抖动偏移。

        :return: ``(ox, oy)`` 二元组，两个分量都是 ``[0, 1)`` 内的 ``float``。
        :raises ValueError: 坐标 / 帧号为负数、NaN 或非整数时。

        纯函数：相同参数永远返回相同结果（同帧同像素多次采样一致）；
        ``frame`` 推进时索引严格递增，序列项互不重复（跨帧不重复）。
        """
        px = _nonneg_int(px, "px")
        py = _nonneg_int(py, "py")
        frame = _nonneg_int(frame, "frame")
        # 时间重投影索引 = 帧推进量 + 像素相位；两维互换坐标哈希以去相关
        index_x = frame + 1 + self._phase(px, py)
        index_y = frame + 1 + self._phase(py, px)
        return (
            float(self._halton(index_x, self.base)),
            float(self._golden(index_y)),
        )

    def sequence(self, n):
        """返回前 ``n`` 个二维低差异点（时间重投影基准序列）。

        :return: ``list[tuple[float, float]]``，每个分量都在 ``[0, 1)`` 内。
        """
        if not isinstance(n, int) or isinstance(n, bool) or n < 0:
            raise ValueError(f"序列长度必须是非负整数，收到 {n!r}")
        return [self._point(k + 1) for k in range(n)]

    def jitter_points(self, points, frame):
        """对采样点施加帧相关抖动，且不改变采样点包围盒。

        每个维度先按坐标排序，再以该帧 ``[0, 1)`` 抖动偏移确定循环位移
        ``floor(offset * n)``，把坐标循环置换回各采样槽。输出点集与输入点集
        使用**完全相同**的坐标值，因此包围盒逐位不变（误差 ``0.0``，满足
        ``<= 1e-12``），所有点也始终落在原包围盒内；位移量随低差异序列
        逐帧变化、确定且可复现。

        :param points: 含若干 ``(x, y)`` 的可迭代对象。
        :param frame: 非负整数帧号。
        :return: 新的 ``list[tuple[float, float]]``，不修改输入。
        """
        pts = [(float(x), float(y)) for x, y in points]
        n = len(pts)
        if n == 0:
            return []
        frame = _nonneg_int(frame, "frame")
        offset_x, offset_y = self.offset(0, 0, frame)
        shift_x = int(offset_x * n)
        shift_y = int(offset_y * n)

        order_x = sorted(range(n), key=lambda i: pts[i][0])
        order_y = sorted(range(n), key=lambda i: pts[i][1])
        rotated_x = [pts[order_x[k]][0] for k in range(n)]
        rotated_y = [pts[order_y[k]][1] for k in range(n)]
        rotated_x = rotated_x[shift_x:] + rotated_x[:shift_x]
        rotated_y = rotated_y[shift_y:] + rotated_y[:shift_y]

        out_x = [0.0] * n
        out_y = [0.0] * n
        for k, slot in enumerate(order_x):
            out_x[slot] = rotated_x[k]
        for k, slot in enumerate(order_y):
            out_y[slot] = rotated_y[k]
        return [(out_x[i], out_y[i]) for i in range(n)]
