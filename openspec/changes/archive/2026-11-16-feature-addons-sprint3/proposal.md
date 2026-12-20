# 附加功能立项（缺陷可视化定位 + 高质量修复建议）

> 已归档。现行设计与验收见[文档索引](../../../../docs/index.md)。 本记录于 2026-12-18 收入历史档案，原任务进度和验证结论见[任务清单](tasks.md)。

> 起草 2026-10-09 ｜ 起草人 蒋励 ｜ 当前技术入口：`docs/README.md`。G1-3/G1-4 已交由独立 change；旧契约三及冻结日期只属历史记录。

## Why

课程《项目要求》鼓励在 MVP 之外做附加功能。0925 周报已写「排 Sprint 3」，但看板与 openspec
至今没有对应条目——写了就得有东西可点，否则会烂尾。四项候选：
1. 缺陷可视化定位：在提交详情页展示提交级特征归因及真实 diff 中的文件与新增行；新增行不代表模型算出的行级风险。
2. 高质量修复建议：基于历史修复提交，对高风险提交给出「参考修复模式」建议。
3. 公开数据集加载与质量治理：~~加载公开 JIT 数据集并治理其固有问题（标签粒度、语种、数据质量）~~ —— 课程 2026/10/12 新增，**已于 2026-10-13 移出本 change**：课程附加功能 (3) 指出现有 JIT 数据集三大缺陷（标签粒度过粗、主要针对 Java、数据质量），而本组单仓库 + SZZ 代理打标的现状恰好完整复刻这三条。已另立 change **`public-dataset-quality`**（Sprint 2 启动，逐条回应三个问题，含「可下载性验证不过则降级并如实说明」的阻塞前置）。
4. ~~预训练语义特征建模~~ —— 课程 2026/10/12 新增，**已于 2026-10-13 移出本 change**：经任课教师指导与课程附加功能 (4)（「早期方法基于专家特征，现在主流方法是预训练模型提取深层语义特征」）判定，语义特征不应作为可选附加，而应提升为模型线主线。已另立 change **`semantic-feature-mainline`**（Sprint 2 启动，Kamei 14 降为基线对照组），规格见该 change 的 `specs/semantic-features/spec.md`（7 条 Requirement，覆盖原 G1-4 全部内容并扩充）。
两项均不在 Sprint 1 交付范围，须先立项以便看板可追踪。

## What Changes

1. 新增看板 Sprint 3 行（或本 change 的 tasks 即对应条目），使 J7 验收「列点得开」。
2. 缺陷可视化定位：前端详情页呈现提交级 SHAP 归因及真实 diff 新增行，缺少源仓库时明确降级，不虚构文件级贡献度或行级概率。
3. 修复参考：读取同仓库 `commit_feature.fix=1` 的历史修复提交，按提交时间倒序输出 Top-K 参考；不称为相似度排序。
4. 公开数据集与语义特征已移出，分别由 `public-dataset-quality`、`semantic-feature-mainline` 独立提出、测试及归档；本 change 不重复规定。

## Capabilities

### New Capabilities

- [defect-visualization](specs/defect-visualization/spec.md)
- [fix-suggestion](specs/fix-suggestion/spec.md)

### Modified Capabilities

无。

- `defect-visualization`：提交级归因与真实 diff 文件 / 新增行展示，缺源仓库时降级。
- `fix-suggestion`：基于历史修复的高风险提交修复建议。
> `public-dataset` 与 `semantic-features` 不由本 change 修改，见各自独立 change。

## Impact

| 项 | 内容 |
|---|---|
| 影响目录 | `frontend/`（详情页）、`data_model/`（可选修复检索脚本）；公开数据集和语义特征由独立 change 负责 |
| 不做什么 | 不改交付模型与 `docs/api/` 的接口路径及字段；不在本 change 实施 G1-3/G1-4 |
| 数据边界 | 检索中间产物不入库；只入库必要的小体积说明 |
| 新增依赖 | 本 change 尚未确定；如引入外部模型或数据，须在实现 PR 单独说明并验收 |
