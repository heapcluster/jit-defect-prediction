# OpenSpec 历史档案

当前功能、接口、表结构和验收条件统一从[文档索引](../docs/index.md)查阅。新的需求与契约按索引里的分包和单篇模板更新对应文档。

| 位置 | 保存内容 |
| --- | --- |
| [旧版规格](specs/) | 旧版能力的 Requirement 和 Scenario。 |
| [变更索引](changes/index.md) | 已归档和已撤回记录，含原历史草案。 |
| [旧版任务模板](TASKS_TEMPLATE.md) | 旧任务记录的字段与验证结构。 |

## 阅读与维护

- 旧版规格、草案和归档对应各自的历史版本。当前功能对应的页面、接口和表见[追溯矩阵](../docs/index.md#4-追溯矩阵)。
- 2026-12-18 完成剩余 10 份历史草案的集中归档，40 条变更均可从归档索引查阅。实际归档日期记录移入历史档案的时间，任务勾选和验收结论按原记录查看。
- 历史记录中的负责人、勾选和测试结果是当时记录。历史证据可从其对应的提交或 PR 查找。撤回原因统一记录在相应 `proposal.md` 的 Withdrawal 节。
- 历史正文保留旧路径、旧接口和旧术语。维护档案时统一标题、标记和导航，并保留原技术结论、任务进度与归档状态。
- 新需求更新 `docs/`。本目录不发起新 change，也不将历史增量合入现行文档。

## 档案格式

- 变更采用官方 spec-driven 目录结构，包括 `proposal.md`、`design.md`（按需）、`tasks.md`、`specs/<capability>/spec.md`。提案依次保留 Why、What Changes、Capabilities（New / Modified）、Impact。设计包含 Decisions，增量规格按 Requirement 和 Scenario 组织，历史证据附件可供追溯。
- 每条变更都有 `.openspec.yaml`，记录 `schema: spec-driven` 和创建日期（`created`）。自定义字段 `x-status` 记录归档状态、`x-archived` 记录实际归档日期、`x-catalog-date` 记录目录排序日期。两批集中归档的目录按创建时间顺序在原日期区间内分散排列，排序日期不代表实际归档日期。纯重构没有增量时标明 `skip_specs: true`。
- 任务标题下先标记已归档或已撤回状态，再按[任务模板](TASKS_TEMPLATE.md)列出四行信息。任务状态反映当时进度，是否撤回以提案的 Withdrawal 节和 `x-status` 为准。四行信息及五节验证属于本项目的历史记录补充格式。
- 维护本地链接时使用相对路径。正文中以代码格式保留的旧路径仅供追溯，不能直接作为当前验收证据。

## 校验

在仓库根目录运行 `python openspec/check_structure.py`，检查全部档案的标记、本地链接、变更索引、元数据、提案与任务格式。OpenSpec CLI 可检查旧规格语法，结果仅表示历史文档可解析。

官方参考：[spec-driven schema](https://github.com/Fission-AI/OpenSpec/blob/main/schemas/spec-driven/schema.yaml)、[归档流程](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md#archive)。
