# decorband

## 题面（可直接粘贴）

装饰带（沿曲线的重复图案 + 自适应间距）。约束：图案沿弧长等距排布且间距误差 ≤1e-9；总数 = round(弧长/间距) 且端点处不溢出；切线连续（相邻图案朝向差有上界）；间距为 0 或负可区分报错；1 万图案不超过 400 ms；非法曲线可区分报错。 工作目录为仓库内的 decorband/。 验收：cd decorband && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd decorband && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
