# lightflicker

## 题面（可直接粘贴）

灯光闪烁（多频正弦 + 幅度包络）。约束：强度为多正弦叠加且始终 ≥0（钳制后仍连续，≤1e-12）；包络按指数衰减且半衰期精确（≤1e-9）；同种子可复现；平均强度等于标称值（≤1%）；10 万次求值不超过 200 ms；非法幅度可区分报错。 工作目录为仓库内的 lightflicker/。 验收：cd lightflicker && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd lightflicker && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
