# 在线交付模型按清单加载

> 已撤回。现行设计与验收见[文档索引](../../../../docs/index.md)。撤回原因见下文 [Withdrawal](#withdrawal)。

## Why

模型线交付清单只登记三款模型，但后端当前遍历 `MODEL_DIR/*.pkl` 并全部加载。若 8 款训练权重整包投放，注册表、默认模型和前端可用模型范围会偏离演示确定的三模型口径；额外模型还可能依赖不在在线环境中的类库。

## What Changes

- 后端读取 `MODEL_DIR/feature_order.txt` 的 `[models]` 和 `[feature_order]`，只加载声明的模型，并核对 14 项输入列序。
- 清单缺失、损坏或特征顺序漂移时拒绝加载，查询服务仍启动；未声明的权重不进入注册表。
- 增加有额外权重、缺失清单、错误列序的回归测试，并同步接口契约。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `predict-api`: 模型注册表仅接受交付清单内、契约列序匹配的权重。

## Impact

仅涉及后端加载器、测试、接口规格；不修改训练结果、特征数值、API 字段或数据库。模型线向后端交付时必须将三个 `.pkl` 与 `feature_order.txt` 同目录投放。

## 不做什么

不把模型权重提交仓库，不加载 8 个训练模型，不改变前端下拉项，不给无权重环境伪造预测结果，不把本变更等同于真实权重加载/性能联调验收。

## Withdrawal

状态：**已撤回，未按本 change 的 delta 合并到活规格**。原 proposal、design、tasks 和 specs 保留为历史记录；旧勾选与证据仅反映当时的实施，不能作为当前验收结论。

原因：原三模型限制已被 expert 八项交付清单取代，见 `data_model/pipelines/expert/models/feature_order.txt`。

后续实施必须以现行 `openspec/specs/` 与 `docs/` 为基线新提 change，经评审和实测后归档。本次只退出活跃队列，不修改产品代码。
