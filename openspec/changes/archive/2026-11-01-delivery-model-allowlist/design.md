# 设计决策

> 已撤回。现行设计与验收见[文档索引](../../../../docs/index.md)。撤回原因见[撤回说明](proposal.md#withdrawal)。

## Context

变更背景与当时的约束见 [proposal.md — Why](proposal.md#why)。

## Goals / Non-Goals

原始范围见 [proposal.md — What Changes](proposal.md#what-changes)；设计边界见下方 Decisions。

## Decisions

1. 复用模型线已入库的交付副本 `feature_order.txt`，不在后端硬编码三模型列表。此清单不是特征权威；列序仍以 `docs/database/commit_feature.md` 冻结契约为准，后端用 `config.FEATURE_COLUMNS` 校验。
2. 采用拒绝加载而非猜测策略：缺清单、重复/非法模型名、列序不符时清空注册表，查询接口仍可启动；预测按现有契约返回 50000，内部错误仅进日志。
3. 逐个加载已声明模型；单个声明权重缺失或反序列化失败只跳过该项，沿用既有降级。目录中的未声明权重不碰、不解析，从而避免可选训练模型的额外运行依赖。真实三模型加载成功与 p95 仍需交付环境验证。

## Risks / Trade-offs

原设计未单列风险章节。历史技术取舍见 Decisions，影响范围见 [proposal.md — Impact](proposal.md#impact)，未完成验证及风险记录见 [tasks.md](tasks.md)。
