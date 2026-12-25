# trend-board — 规格增量（已撤回，现行口径见[文档索引](../../../../../../docs/index.md)）

## Purpose

按周/月聚合展示风险随时间的变化趋势，回答「风险随时间怎么变」。

## ADDED Requirements

### Requirement: 折线图

趋势看板 MUST 用 ECharts 绘制折线图：x 轴为 `period`，y 轴为 `avg_risk`（0~1 直接画轴，MUST NOT 转百分比）。粒度 MUST 支持 `week`（默认）与 `month`。

#### Scenario: 按周展示

- **WHEN** 用户选「周」粒度并查询
- **THEN** 折线 x 轴显示周周期（如 `2026-W30`），y 轴按 0~1 画平均风险

### Requirement: 汇总卡片

看板 MUST 展示三项汇总：提交总数（`commit_count` 求和）、高风险数（`high_risk_count` 求和）、平均风险（按 `commit_count` 加权平均，MUST NOT 简单算术平均）。

#### Scenario: 加权平均

- **WHEN** 各周期 `commit_count` 不相等
- **THEN** 平均风险按 `Σ(avg_risk × commit_count) / Σ(commit_count)` 计算

### Requirement: 明细表

看板 MUST 展示与图上数据点一一对应的明细表（`period` / `commit_count` / `avg_risk` / `high_risk_count`）。

#### Scenario: 明细对齐

- **WHEN** 折线图有 N 个数据点
- **THEN** 明细表恰有 N 行，且与图上周期一一对应

### Requirement: 数据点不足

当 `series` 少于 2 个数据点时，MUST NOT 画折线，只显示明细表并提示「数据点不足，无法绘制趋势」。

#### Scenario: 单周期数据

- **WHEN** 查询结果只有 1 个周期
- **THEN** 不画折线，显示明细表与「数据点不足」提示

### Requirement: 点击数据点跳转

看板 MUST 支持点击数据点跳转风险列表页，时间范围自动收窄到该周期，用 query 参数带回 `start_time`/`end_time`。

#### Scenario: 点击周数据点

- **WHEN** 用户点击折线图上某个周数据点
- **THEN** 跳转风险列表页，`start_time`/`end_time` 收窄到该周（周粒度）或该月（月粒度）范围

#### Scenario: 请求期间改筛选器不污染粒度

- **WHEN** 用户发起周查询后、响应返回前，把粒度单选切为月但不点查询
- **THEN** 加载完成后的下钻仍按**周**（本次请求快照的粒度）解析数据点，MUST NOT 按切换后的月粒度解析

#### Scenario: 乱序响应不错配

- **WHEN** 两个粒度查询并发，后发的先返回、先发的后返回
- **THEN** 过期响应被丢弃，`series` 与展示粒度始终对应，MUST NOT 出现旧响应覆盖新结果或粒度错配
