# default-model-resolution — 撤回说明

> 已撤回。现行设计与验收见[文档索引](../../../../docs/index.md)。

状态：**已撤回，未按本 change 的 delta 合并到活规格**。原 proposal、design、tasks 和 specs 保留为历史记录；旧勾选与证据仅反映当时的实施，不能作为当前验收结论。

原因：`runtime_setting.champion_model` 已下线；当前缺省模型按已加载注册表的 `version_key` 解析，见 `docs/database/model.md` 与 `docs/api/predict.md`。

后续实施必须以现行 `openspec/specs/` 与 `docs/` 为基线新提 change，经评审和实测后归档。本次只退出活跃队列，不修改产品代码。
