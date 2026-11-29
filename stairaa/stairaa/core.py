"""stairaa 核心 API：像素内解析面积覆盖率（仅使用 Python 标准库）。

语义模型
========

每条有向边 ``p0 -> p1`` 定义一个覆盖区域：

1. 边直线**左侧**的半平面 ``cross(d, q - p0) >= 0``（``d = p1 - p0``）；
2. 对**斜向边**（两轴均有跨度），再与边端点的轴对齐包围盒求交，形成
   阶梯式有限覆盖区（端点 x/y 坐标必须落在端点取值区间内）。
   轴对齐边（水平/竖直）的退化轴没有面积意义，其语义为纯半平面——
   一条水平（竖直）边把它所在直线一侧的整个像素区域覆盖，这也与
   超采样点判据（落在直线哪一侧）完全一致。

像素 ``(px, py)`` 对应单位方块 ``[px-0.5, px+0.5] x [py-0.5, py+0.5]``。
多条边的覆盖区域在方块内按**并集**求解析多边形面积，因此：

* 覆盖率天然落在 ``[0, 1]``，不会因边数叠加而超过 1；
* 重合/包含的边在区间合并时只计一次，不重复计权；
* 边界不穿过像素内部时结果精确为 0.0 / 1.0。

实现方式：Sutherland-Hodgman 半平面裁剪得到每条边的凸多边形，再对所有
多边形按顶点 x 坐标分竖板，板内对 y 区间做并集合并后精确积分。
"""

import math

_EPS = 1e-13
_SNAP = 1e-12


# --------------------------------------------------------------------------
# 输入校验
# --------------------------------------------------------------------------

def _as_number(value, name):
    """把坐标/像素参数转为有限 float，类型与数值错误分别抛不同异常。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} 必须是实数")
    f = float(value)
    if math.isnan(f) or math.isinf(f):
        raise ValueError(f"{name} 不能是 NaN 或无穷大")
    return f


def _prepare_edges(edges):
    """校验边列表，返回紧凑记录 (p0x,p0y,dx,dy,minx,maxx,miny,maxy)。"""
    if not isinstance(edges, (list, tuple)):
        raise TypeError("edges 必须是边的列表")
    if len(edges) == 0:
        raise ValueError("edges 不能为空：至少需要一条边")

    records = []
    for ei, edge in enumerate(edges):
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"第 {ei} 条边必须包含恰好两个端点")
        pts = []
        for pi, point in enumerate(edge):
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError(f"第 {ei} 条边的端点 {pi} 必须是二维点 (x, y)")
            x = _as_number(point[0], f"edges[{ei}][{pi}].x")
            y = _as_number(point[1], f"edges[{ei}][{pi}].y")
            pts.append((x, y))
        (x0, y0), (x1, y1) = pts
        if x0 == x1 and y0 == y1:
            raise ValueError(f"第 {ei} 条边长度为零，方向未定义")
        records.append((
            x0, y0, x1 - x0, y1 - y0,
            min(x0, x1), max(x0, x1),
            min(y0, y1), max(y0, y1),
        ))
    return records


def _check_pixel(px, py):
    x = _as_number(px, "px")
    y = _as_number(py, "py")
    if x < 0.0 or y < 0.0:
        raise ValueError("像素坐标 px/py 不能为负")
    return x, y


# --------------------------------------------------------------------------
# 多边形裁剪与并集面积
# --------------------------------------------------------------------------

def _clip(poly, a, b, c):
    """Sutherland-Hodgman：保留满足 a*x + b*y + c >= 0 的部分。"""
    if not poly:
        return poly
    out = []
    ax, ay = poly[-1]
    fa = a * ax + b * ay + c
    for bx, by in poly:
        fb = a * bx + b * by + c
        if fb >= -_EPS:
            if fa < -_EPS:  # 外 -> 内：先插入交点
                t = fa / (fa - fb)
                out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
            out.append((bx, by))
        elif fa >= -_EPS:  # 内 -> 外：插入交点
            t = fa / (fa - fb)
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
        ax, ay, fa = bx, by, fb
    return out


_FULL = object()  # _edge_polygon 哨兵：该边单独覆盖整个像素方块


def _edge_polygon(record, x0, y0, x1, y1):
    """单条边覆盖区域与像素方块求交。

    返回：
      None       —— 无面积（某裁剪平面把整个方块排除）；
      _FULL      —— 整个方块都在覆盖区内（并集必为 1，可短路）；
      多边形列表 —— 部分覆盖的凸多边形。
    """
    p0x, p0y, dx, dy, minx, maxx, miny, maxy = record

    # 裁剪半平面：cross(d, q-p0) = -dy*x + dx*y + (dy*p0x - dx*p0y) >= 0
    planes = [(-dy, dx, dy * p0x - dx * p0y)]
    if dx != 0.0 and dy != 0.0:
        # 斜向边：阶梯式有限区域，用端点 bbox 裁剪
        planes.append((1.0, 0.0, -minx))   # x >= minx
        planes.append((-1.0, 0.0, maxx))   # x <= maxx
        planes.append((0.0, 1.0, -miny))   # y >= miny
        planes.append((0.0, -1.0, maxy))   # y <= maxy
    # 水平/竖直边：仅半平面（退化轴的 bbox 约束会把区域压成零面积）

    corners = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))

    # 快速全内 / 全外判定：所有角点相对每个平面的位置
    full = True
    for a, b, c in planes:
        all_in = True
        for cx, cy in corners:
            if a * cx + b * cy + c < -_EPS:
                all_in = False
                break
        if not all_in:
            full = False
            all_out = True
            for cx, cy in corners:
                if a * cx + b * cy + c >= -_EPS:
                    all_out = False
                    break
            if all_out:
                return None  # 该平面把整个方块排除 -> 无面积
    if full:
        return _FULL

    poly = list(corners)
    for a, b, c in planes:
        poly = _clip(poly, a, b, c)
        if not poly:
            return None
    return poly


def _half_plane_excludes(record, x0, y0, x1, y1):
    """廉价判定：边的主半平面是否完全不覆盖该方块（True = 可跳过）。

    线性函数在轴对齐方块上的极值出现在角点；四个角点全部在外侧时，
    该边对该像素面积为零，无需构造多边形。bbox 约束只会进一步缩小区域，
    因此这是安全的保守剪枝。
    """
    p0x, p0y, dx, dy = record[0], record[1], record[2], record[3]
    a, b, c = -dy, dx, dy * p0x - dx * p0y
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        if a * cx + b * cy + c >= -_EPS:
            return False  # 至少一个角点在覆盖侧
    return True


def _merged_length(intervals):
    """同一轴上至多两个区间 [lo,hi] 的并集总长度。"""
    ivs = [(lo, hi) for lo, hi in intervals if hi - lo > _EPS]
    if not ivs:
        return 0.0
    if len(ivs) == 1:
        return ivs[0][1] - ivs[0][0]
    (a0, a1), (b0, b1) = ivs
    if a1 >= b0 - _EPS:  # 相接/重叠
        return max(a1, b1) - min(a0, b0)
    return (a1 - a0) + (b1 - b0)


def _union_area(polys, x0, y0, x1, y1):
    """像素方块内多个凸多边形的并集解析面积（竖板区间合并积分）。"""
    xs = {x0, x1}
    for poly in polys:
        for vx, _vy in poly:
            xs.add(vx)
    coords = sorted(xs)

    # 合并数值上不可区分的 x，避免零宽竖板
    slabs = [coords[0]]
    for x in coords[1:]:
        if x - slabs[-1] > _EPS:
            slabs.append(x)

    total = 0.0
    for k in range(len(slabs) - 1):
        xa, xb = slabs[k], slabs[k + 1]
        xm = (xa + xb) * 0.5
        intervals = []
        for poly in polys:
            ys = []
            n = len(poly)
            for i in range(n):
                ax, ay = poly[i]
                bx, by = poly[(i + 1) % n]
                if (ax <= xm <= bx) or (bx <= xm <= ax):
                    if ax != bx:  # 竖边不会在板内产生截面
                        ys.append(ay + (by - ay) * (xm - ax) / (bx - ax))
            if len(ys) >= 2:
                intervals.append((min(ys), max(ys)))
        if not intervals:
            continue
        intervals.sort()
        lo, hi = intervals[0]
        for ilo, ihi in intervals[1:]:
            if ilo <= hi + _EPS:  # 相接/重叠 -> 并集合并，重合不重复计
                if ihi > hi:
                    hi = ihi
            else:
                total += (hi - lo) * (xb - xa)
                lo, hi = ilo, ihi
        total += (hi - lo) * (xb - xa)

    return total


def _axis_extrema(records):
    """把所有轴对齐半平面边合并为至多 4 个全局极值边界（一次完成）。

    返回 (y_ge, y_le, x_le, x_ge)，None 表示该方向无此类边：
      y_ge：水平 dx>0 边并集 -> 覆盖 y >= y_ge（取最小 L）
      y_le：水平 dx<0 边并集 -> 覆盖 y <= y_le（取最大 U）
      x_le：竖直 dy>0 边并集 -> 覆盖 x <= x_le（取最大 L）
      x_ge：竖直 dy<0 边并集 -> 覆盖 x >= x_ge（取最小 R）
    斜向边单独返回。
    """
    y_ge = y_le = x_le = x_ge = None
    slanted = []
    for record in records:
        dx, dy = record[2], record[3]
        if dx != 0.0 and dy != 0.0:
            slanted.append(record)
        elif dx != 0.0:  # 水平边
            yline = record[1]
            if dx > 0.0:
                y_ge = yline if y_ge is None else min(y_ge, yline)
            else:
                y_le = yline if y_le is None else max(y_le, yline)
        else:            # 竖直边
            xline = record[0]
            if dy > 0.0:
                x_le = xline if x_le is None else max(x_le, xline)
            else:
                x_ge = xline if x_ge is None else min(x_ge, xline)
    return y_ge, y_le, x_le, x_ge, slanted


def _pixel_coverage(y_ge, y_le, x_le, x_ge, slanted, x0, y0, x1, y1):
    """单像素覆盖率，轴对齐极值已全局预算好，slanted 为本像素命中的斜边。"""
    polys = []

    def _add_strip(rx0, ry0, rx1, ry1):
        rx0 = max(rx0, x0); rx1 = min(rx1, x1)
        ry0 = max(ry0, y0); ry1 = min(ry1, y1)
        if rx1 - rx0 > _EPS and ry1 - ry0 > _EPS:
            polys.append([(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)])

    has_axis = not (y_ge is None and y_le is None and x_ge is None and x_le is None)

    # 无斜边：轴对齐并集解析式 area(H∪V)=lenY*W + lenX*H - lenY*lenX
    if not slanted:
        if not has_axis:
            return 0.0
        y_iv = []
        if y_le is not None:
            y_iv.append((y0, min(y_le, y1)))
        if y_ge is not None:
            y_iv.append((max(y_ge, y0), y1))
        x_iv = []
        if x_le is not None:
            x_iv.append((x0, min(x_le, x1)))
        if x_ge is not None:
            x_iv.append((max(x_ge, x0), x1))
        len_y = _merged_length(y_iv)
        len_x = _merged_length(x_iv)
        w, h = x1 - x0, y1 - y0
        area = (len_y * w + len_x * h - len_y * len_x) / (w * h)
        if area <= _SNAP:
            return 0.0
        if area >= 1.0 - _SNAP:
            return 1.0
        return float(min(1.0, max(0.0, area)))

    # 有斜边：先算轴对齐带，并集若已铺满整个像素即可直接短路
    if y_ge is not None:
        _add_strip(x0, y_ge, x1, y1)
    if y_le is not None:
        _add_strip(x0, y0, x1, y_le)
    if x_ge is not None:
        _add_strip(x_ge, y0, x1, y1)
    if x_le is not None:
        _add_strip(x0, y0, x_le, y1)

    w, h = x1 - x0, y1 - y0
    if has_axis:
        y_iv = []
        if y_le is not None:
            y_iv.append((y0, min(y_le, y1)))
        if y_ge is not None:
            y_iv.append((max(y_ge, y0), y1))
        x_iv = []
        if x_le is not None:
            x_iv.append((x0, min(x_le, x1)))
        if x_ge is not None:
            x_iv.append((max(x_ge, x0), x1))
        len_y = _merged_length(y_iv)
        len_x = _merged_length(x_iv)
        if (len_y * w + len_x * h - len_y * len_x) >= w * h - _SNAP:
            return 1.0

    for record in slanted:
        if _half_plane_excludes(record, x0, y0, x1, y1):
            continue
        poly = _edge_polygon(record, x0, y0, x1, y1)
        if poly is _FULL:
            return 1.0          # 单条边已覆盖整个方块，并集必为 1
        if poly is not None and len(poly) >= 3:
            polys.append(poly)

    if not polys:
        return 0.0
    area = _union_area(polys, x0, y0, x1, y1)
    if area <= _SNAP:
        return 0.0
    if area >= 1.0 - _SNAP:
        return 1.0
    if area < 0.0:
        return 0.0
    if area > 1.0:
        return 1.0
    return float(area)


def _coverage_rect(records, x0, y0, x1, y1):
    y_ge, y_le, x_le, x_ge, slanted = _axis_extrema(records)
    return _pixel_coverage(y_ge, y_le, x_le, x_ge, slanted, x0, y0, x1, y1)


# --------------------------------------------------------------------------
# 公开 API
# --------------------------------------------------------------------------

class StairAA:
    """阶梯几何解析抗锯齿覆盖率。"""

    def coverage(self, edges, px, py):
        """单像素覆盖率，返回 [0, 1] 内的 float。"""
        records = _prepare_edges(edges)
        x, y = _check_pixel(px, py)
        return _coverage_rect(records, x - 0.5, y - 0.5, x + 0.5, y + 0.5)

    def apply(self, edges, w, h):
        """整图覆盖率，返回 h 行、每行 w 个 float 的二维列表。"""
        records = _prepare_edges(edges)
        if isinstance(w, bool) or not isinstance(w, int):
            raise TypeError("w 必须是整数")
        if isinstance(h, bool) or not isinstance(h, int):
            raise TypeError("h 必须是整数")
        if w <= 0 or h <= 0:
            raise ValueError("w/h 必须为正整数")

        # 轴对齐半平面只需全局合并一次为至多 4 个极值；斜向边按 bbox 分桶。
        y_ge, y_le, x_le, x_ge, slant_records = _axis_extrema(records)
        has_axis = not (y_ge is None and y_le is None
                        and x_ge is None and x_le is None)

        cells = {}
        for record in slant_records:
            minx, maxx, miny, maxy = record[4], record[5], record[6], record[7]
            i0 = max(0, math.ceil(minx - 0.5 - _EPS))
            i1 = min(w - 1, math.floor(maxx + 0.5 + _EPS))
            j0 = max(0, math.ceil(miny - 0.5 - _EPS))
            j1 = min(h - 1, math.floor(maxy + 0.5 + _EPS))
            if i0 > i1 or j0 > j1:
                continue
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1):
                    cells.setdefault((i, j), []).append(record)

        empty = ()
        result = []
        for j in range(h):
            row = []
            y0, y1 = j - 0.5, j + 0.5
            for i in range(w):
                x0, x1 = i - 0.5, i + 0.5
                sl = cells.get((i, j))
                if sl is None:
                    if not has_axis:
                        row.append(0.0)
                        continue
                    sl = empty
                row.append(_pixel_coverage(
                    y_ge, y_le, x_le, x_ge, sl, x0, y0, x1, y1))
            result.append(row)
        return result
