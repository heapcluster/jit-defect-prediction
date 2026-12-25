# 附加功能 — 设计要点

> 已归档。现行设计与验收见[文档索引](../../../../docs/index.md)。

## Context

变更背景与当时的约束见 [proposal.md — Why](proposal.md#why)。

## Goals / Non-Goals

原始范围见 [proposal.md — What Changes](proposal.md#what-changes)；设计边界见下方 Decisions。

## Decisions

### 缺陷可视化定位

- 数据源：复用 `python -m pipelines.expert.predict` 产出的 `prediction_result.csv` 与 SHAP 归因结果。
- 前端：提交详情页在「风险分 + SHAP 归因」区下方新增「定位」子页，按文件聚合 SHAP 绝对值，
  可下钻到具体代码行（行级高亮依赖 `data_model/` 提供的行级归因，若仅特征级则先展示特征→文件映射）。
- 边界：行级数据缺失时降级为特征级，并在页面标注「行级数据待补」。

### 高质量修复建议

- 检索：在 `data_model/` 新增脚本，按缺陷关键词 / 修复语义从已标记样本集检索历史修复提交。
- 输出：对当前高风险提交返回 Top-K 参考修复模式（提交摘要 + 改动文件模式），不自动改代码。
- 边界：仅作建议，定位为「建议性」，与系统整体「预警不拦截」一致。

### 公开数据集加载与质量治理（G1-3）—— 已于 2026-10-13 移出本 change

- **去向**：另立 change **`public-dataset-quality`**（Sprint 2 启动），完整设计要点见该 change 的 `design.md`。
- **移出理由**：课程附加功能 (3) 指出现有 JIT 数据集三大缺陷（标签粒度过粗 / 主要针对 Java / 数据质量），而本组「单仓库 + SZZ 代理打标」恰好完整复刻这三条 —— 属范围承诺而非可选增强，故提升为独立 change 逐条回应。
- 本节保留仅为留痕，**不再维护**；口径以 `public-dataset-quality` 为准。

### 预训练语义特征建模（G1-4）—— 已于 2026-10-13 移出本 change

- **去向**：另立 change **`semantic-feature-mainline`**（Sprint 2 启动，Kamei 14 降为基线对照组），完整设计要点见该 change 的 `design.md`（D1 双路线 / D2 环境隔离 / D3 变更文本构造 / D4 落盘与契约边界 / D5 切分复用 / D6 论文方法论补做 / D7 降级标注 / D8 交付边界）。
- **移出理由**：课程附加功能 (4) 明确「早期方法基于专家特征（Kamei 14），现在主流方法是预训练模型提取深层语义特征」；任课教师 2026-10-13 指导模型线路不能采用老旧方案。语义特征作为「可选附加」与课程定性冲突，故提升为主线。
- 本节保留仅为留痕，**不再维护**；口径以 `semantic-feature-mainline` 为准。

## Risks / Trade-offs

原设计未单列风险章节。历史技术取舍见 Decisions，影响范围见 [proposal.md — Impact](proposal.md#impact)，未完成验证及风险记录见 [tasks.md](tasks.md)。
