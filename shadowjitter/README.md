# shadowjitter

## 题面（可直接粘贴）

阴影采样抖动（低差异序列 + 时间重投影）。约束：抖动偏移由低差异序列（Halton/黄金比）给出且值域 [0,1)；同一帧同像素多次采样一致（确定性），跨帧序列不重复（周期可测）；抖动不得改变采样点包围盒（≤1e-12）；1 万次不超过 300 ms；非法基数可区分报错。 工作目录为仓库内的 shadowjitter/。 验收：cd shadowjitter && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd shadowjitter && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
