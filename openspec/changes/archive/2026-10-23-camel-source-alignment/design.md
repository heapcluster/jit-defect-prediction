# 设计决策

> 已归档。现行设计与验收见[文档索引](../../../../docs/index.md)。

## Context

变更背景与当时的约束见 [proposal.md — Why](proposal.md#why)。

## Goals / Non-Goals

原始范围见 [proposal.md — What Changes](proposal.md#what-changes)；设计边界见下方 Decisions。

## Decisions

1. 保持上游选定的 tag/commit，避免再换版本使已产出的 8 模型证据失效。使用官方 `git ls-remote` 的 peeled tag 核验完整提交。
2. 登记基准来自 `866b7dc` 中的 `commit_extract_stats.md` 与 `szz_labeling_stats.md`；既有报告中错误的 AMQ/None 文案只做透明勘误，保留原始统计与耗时，不伪造重跑。
3. 自检只有在完整基准已登记、输入条数等于固定版本总数时才可比。尚未登记、子集以及其他规模输入都不能报告「通过」。完整输入判据不符时在回溯和写标签之前失败退出。
4. 修复限定在源切换造成的口径漂移；训练算法、模型交付字段及两套 SZZ 的标签算法不变。报告生成的回归测试使用合成提交，不覆盖已提交的真实报告。

## Risks / Trade-offs

原设计未单列风险章节。历史技术取舍见 Decisions，影响范围见 [proposal.md — Impact](proposal.md#impact)，未完成验证及风险记录见 [tasks.md](tasks.md)。
