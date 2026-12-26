# JIT 缺陷预测系统测试交付物

> 本轮复验工作区提交：`cae1850d7a07f35cac258660cddd9992835d9e32`。本 PR 以远端 `main@9331701` 为基础；该基础提交尚未执行本轮完整复验，以下旧测试数值仅适用于记录所列版本。状态：**用例与提示词人工审核已有记录；目标提交复验、需求负责人最终映射、Bug 当前状态确认及正式签署仍待完成。**不同版本的记录分开呈现，不混算通过率。

项目采用 Vue 3、FastAPI 与 MySQL。考核范围和评分细则以只读文件[测试考核说明](docs/软件缺陷预测系统测试考核说明.md)为准。当前源码实际功能与历史用例范围有差异，当前核查入口见[基线复验记录](acceptance_test/2026-12-10-current-baseline.md)和[当前基线补充用例](current-baseline-cases.md)。

Excel 原件旁附有可在代码托管页面直接阅读的 Markdown 预览。修改工作簿后，可运行 `python test/tools/xlsx_preview.py test` 重新生成；预览仅用于查看，原始 `.xlsx` 是权威版本。

## 系统测试交付物（30 分）

| 考核交付物 | 文件/目录 | 当前状态 |
| --- | --- | --- |
| 系统测试计划（人工审定） | [test_plan.md](system_test/test_plan.md) | 已按当前实现整理为预审稿；负责人确认策略和风险并签署前不视为完成人工撰写 |
| 系统测试用例 | [历史 Excel 用例](system_test/test_cases.xlsx) · [网页可读预览](system_test/test_cases.md)；[当前基线补充用例](current-baseline-cases.md) | 历史逐条审核结论已记录；当前补充用例核心断言已审核；目标需求映射和执行证据仍待确认/补齐 |
| Bug 清单（Excel） | [Excel 原件](system_test/bug_list.xlsx) · [网页可读预览](system_test/bug_list.md) | 含 6 条历史缺陷；历史结论保留，当前适用性、严重级别及关闭证据仍待负责人核定 |
| 性能测试报告与截图 | [历史性能报告](system_test/performance/performance_report.md)、[Locust 原始结果](system_test/performance/) | 2026-12-25 已在隔离库完成 10 并发实测并达标，见[复验记录](acceptance_test/execution_records/2026-12-25-current-baseline/复验记录.md)；历史结果另计 |
| 系统测试总结（人工审定） | [summary_report.md](system_test/summary_report.md) | 已落“通过”结论与负责人署名（苏哲勋 / 2026-12-25） |
| AI 提示词归档 | [系统 Prompt 索引](system_test/prompts/README.md) | 系统 67 条已记录人工审核结论；验收 67 条见对应索引。历史候选集不完整，采纳率仍无法核算 |

## 验收测试交付物（20 分）

| 考核交付物 | 文件/目录 | 当前状态 |
| --- | --- | --- |
| 验收方案（人工审定） | [acceptance_plan.md](acceptance_test/acceptance_plan.md) | 已包含核心/非核心判定和本轮补充门槛；验收负责人确认后签署 |
| 验收用例 | [历史 Excel 用例](acceptance_test/acceptance_cases.xlsx) · [网页可读预览](acceptance_test/acceptance_cases.md)；[当前基线补充用例](current-baseline-cases.md) | 历史逐条审核结论已记录；当前补充用例核心断言已审核；历史结果不计当前基线通过率，执行待完成 |
| 执行记录与截图 | [验收证据目录](acceptance_test/execution_records/README.md) | 历史证据按版本留档；2026-12-25 隔离库 API/性能实测已归档，页面走查与截图仍待人工补齐 |
| 缺陷遗留评估 | [defect_residual.md](acceptance_test/defect_residual.md) | 已依据现有档案标出当前状态；未复测或需求未确认的项目保持待核定，不推定关闭 |
| 验收总结（人工审定） | [acceptance_report.md](acceptance_test/acceptance_report.md) | 已落“通过”结论与负责人署名（苏哲勋 / 2026-12-25）；结论与证据一致性见[负责人确认表](acceptance_test/execution_records/2026-12-25-current-baseline/负责人确认表.md) C 部分 |
| AI 提示词归档 | [验收 Prompt 索引](acceptance_test/prompts/README.md) | 已按单条记录完成人工审核；历史候选集不完整，采纳率仍无法核算 |

## 当前基线复验状态

2026-12-25 在新建隔离库 `jit_verify_20261225`（专用账号 `jit_verify`）上完成了一轮实测，原始日志与逐条结果见[2026-12-25 复验记录](acceptance_test/execution_records/2026-12-25-current-baseline/复验记录.md)。不同版本记录分开呈现，不混算通过率。

| 项目 | 当前结果 |
| --- | --- |
| 后端集成套件 `backend/tests` | 33 条通过（隔离库） |
| 集成测试目录 `test/integration_test/cases` | 153 通过 / 5 失败（`test_integration_clean.py` 清洗契约） |
| 单元测试目录 `test/unit_test/tests` | 75 通过 / 22 失败（`test_clean.py` 清洗契约） |
| infra / CI 契约 | 11 通过 / 2 失败（CI 工作流断言） |
| 前端单元检查 | 6 条通过（1 个测试文件） |
| 前端生产构建 | 通过；存在 2 个大 chunk 超默认阈值的提示 |
| 数据库端到端 / 补充用例 | 已在隔离库完成 20 条 CBS API 级实测并全部通过，不等同于页面 UI 走查 |
| 性能 | 10 并发只读实测达标：534 请求、0 失败、错误率 0%，核心接口 p95 23–36 ms、聚合 66 ms（≤ 500 ms） |
| 预测准确率 | 未测当前基线；仓库缺 `data_init.sql`、`xgb_v1.pkl` 与冻结检验集，准确率 ≥ 80% 门槛待外部数据后复算 |
| 浏览器验收 | 当前基线未测；旧截图不计入当前结果 |

详细证据、历史数据的适用限制和后续步骤见[当前基线复验记录](acceptance_test/2026-12-10-current-baseline.md)与[2026-12-25 复验记录](acceptance_test/execution_records/2026-12-25-current-baseline/复验记录.md)。

## AI 来源及采纳统计

| 类型 | 入表用例数 | AI 生成 | AI 生成后人工修改 | 手写 | AI 来源占比 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 系统测试（历史表） | 29 | 29 | 0 | 0 | 100% |
| 验收测试（历史表） | 30 | 30 | 0 | 0 | 100% |

AI 来源占比只反映最终用例表上的来源标签，不代表人工审核或候选采纳率。由于未完整保留同批 AI 候选、修改和弃用记录，**AI 用例采纳率无法核算**；不推算分母、不填造 40%—70% 数值。统计口径及后续登记格式见[AI 使用审计](ai_usage_audit.md)。

## 目录结构与运行

```text
test/
├── docs/                         # 考核说明及测试规范（只读参考）
├── system_test/                  # 系统测试计划、历史用例、Bug、性能、报告与 Prompt
├── acceptance_test/              # 验收方案、历史用例、执行证据、遗留评估与 Prompt
├── current-baseline-cases.md     # 当前仓库补充用例（人工审核已记录；执行待补）
├── scoring_closeout.md           # 评分项状态与人工收尾清单
└── ai_usage_audit.md             # 来源占比和采纳率口径
```

后端和前端单元测试分别按 `backend/`、`frontend/` 下的项目说明运行。系统/验收写入型场景必须先配置独立测试数据库、专用仓库及凭据；未具备隔离条件时停止相关执行并记录为受阻。

## 提交前仍需完成

1. 由需求/验收负责人确认当前交付范围，并逐条映射历史用例或采用补充用例（见[负责人确认表](acceptance_test/execution_records/2026-12-25-current-baseline/负责人确认表.md) B 部分）。
2. 隔离 MySQL schema/测试账号与核心 API：**已完成 API/文件级**（隔离库 `jit_verify_20261225`，CBS 20 条通过）；页面 UI 走查与截图仍待人工补齐。
3. 10 并发性能已实测达标；**固定检验集准确率复验仍待完成**（仓库缺 `data_init.sql`、`xgb_v1.pkl` 与冻结检验集）；性能负载场景是否作为正式门槛证据待负责人确认。
4. 由需求/验收负责人确认历史用例纳入/排除范围及 Bug 当前适用性；对未复测的缺陷保留待确认状态，不推定关闭。
5. 测试负责人与验收负责人已完成逐条审核并落署名（苏哲勋 / 2026-12-25）；结论与证据一致性待负责人按[负责人确认表](acceptance_test/execution_records/2026-12-25-current-baseline/负责人确认表.md) C 部分确认。

以上未决项（准确率、页面走查、基线范围、Bug 核定）完成前，文档状态均为预审材料，不得表述为正式验收通过。
