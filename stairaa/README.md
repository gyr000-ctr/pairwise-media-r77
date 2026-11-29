# stairaa

## 题面（可直接粘贴）

阶梯几何抗锯齿（解析覆盖率）。约束：覆盖率由像素内多条边的解析面积给出，与 64 倍超采样对照 ≤1e-3；覆盖率在 [0,1] 且多边叠加时按并集处理（不得简单相加超过 1）；全内/全外像素精确（≤1e-12）；边重合处不重复计权；1 万像素不超过 500 ms；非法边可区分报错。 工作目录为仓库内的 stairaa/。 验收：cd stairaa && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd stairaa && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
