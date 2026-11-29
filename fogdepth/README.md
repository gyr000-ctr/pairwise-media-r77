# fogdepth

## 题面（可直接粘贴）

深度雾（指数平方 + 高度修正）。约束：透过率为 exp(-(d·ρ)²) 的解析式且与数值积分 ≤1e-6；高度修正按指数衰减且单调；d=0 时透过率为 1（≤1e-12）；远距离趋 0（≤1e-6）；10 万次求值不超过 200 ms；非法密度可区分报错。 工作目录为仓库内的 fogdepth/。 验收：cd fogdepth && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd fogdepth && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
