# JIT 缺陷预测系统测试交付物

> 本轮复验工作区提交：`cae1850d7a07f35cac258660cddd9992835d9e32`。本 PR 以远端 `main@9331701` 为基础；该基础提交尚未执行本轮完整复验，以下旧测试数值仅适用于记录所列版本。状态：**材料可供预审；完成目标提交复验、需求映射和人工复核后再正式验收。**不同版本的记录分开呈现，不混算通过率。

项目采用 Vue 3、FastAPI 与 MySQL。考核范围和评分细则以只读文件[测试考核说明](docs/软件缺陷预测系统测试考核说明.md)为准。PR 基线 `main@9331701` 的功能按[文档索引](../docs/index.md)覆盖登录与多用户、存储、收集、清洗、训练、预测、评估及解释/定位。本轮复验记录来自旧工作区 `cae1850`，不适用于该 PR 基线；完整核查入口见[基线复验记录](acceptance_test/2026-12-10-current-baseline.md)和[当前基线补充用例](current-baseline-cases.md)。

## 单元测试与集成测试（各 25 分）

| 测试类型 | 交付入口 | 当前记录 |
| --- | --- | --- |
| 单元测试 | [单元测试说明与代码](unit_test/README.md) | 106 条用例，来源统计为 AI 生成 81、AI 生成后人工修改 20、手写 5；覆盖率与人工审核记录见其目录 |
| 集成测试 | [集成测试说明](integration_test/README.md)、[集成报告](integration_test/report.md) | 156 条用例，来源统计为 AI 生成 138、AI 生成后人工修改 13、手写 5；包含 API 契约、联调及证据 |

以上数量和状态沿用各自交付记录；本 PR 只调整系统与验收材料，不变更单元/集成用例或结果。

## 系统测试交付物（30 分）

| 考核交付物 | 文件/目录 | 当前状态 |
| --- | --- | --- |
| 系统测试计划（人工审定） | [test_plan.md](system_test/test_plan.md) | 已按当前实现整理为预审稿；负责人确认策略和风险并签署前不视为完成人工撰写 |
| 系统测试用例 | [历史 Excel 用例](system_test/test_cases.xlsx)；[当前基线补充用例](current-baseline-cases.md) | 历史表保留原记录；当前用例待需求映射、逐条审核和执行 |
| Bug 清单（Excel） | [bug_list.xlsx](system_test/bug_list.xlsx) | 含 6 条历史缺陷；当前严重级别和关闭证据需按交付基线复核 |
| 性能测试报告与截图 | [历史性能报告](system_test/performance/performance_report.md)、[Locust 原始结果](system_test/performance/) | 历史结果保留；本轮 10 并发门槛尚无当前基线实测 |
| 系统测试总结（人工审定） | [summary_report.md](system_test/summary_report.md) | 当前证据、限制和结论已整理；需负责人审核签署，正式结论暂为待验收 |
| AI 提示词归档 | [系统 Prompt 索引](system_test/prompts/README.md) | 按主题及单条记录归档；不证明原始 AI 候选集完整 |

## 验收测试交付物（20 分）

| 考核交付物 | 文件/目录 | 当前状态 |
| --- | --- | --- |
| 验收方案（人工审定） | [acceptance_plan.md](acceptance_test/acceptance_plan.md) | 已包含核心/非核心判定和本轮补充门槛；验收负责人确认后签署 |
| 验收用例 | [历史 Excel 用例](acceptance_test/acceptance_cases.xlsx)；[当前基线补充用例](current-baseline-cases.md) | 历史表 30 条不直接视为当前通过；当前用例待需求映射及执行 |
| 执行记录与截图 | [验收证据目录](acceptance_test/execution_records/README.md) | 历史证据按版本留档；本轮当前基线的系统执行证据尚未齐备 |
| 缺陷遗留评估 | [defect_residual.md](acceptance_test/defect_residual.md) | 历史缺陷已归集；当前基线逐项影响和遗留状态待复核 |
| 验收总结（人工审定） | [acceptance_report.md](acceptance_test/acceptance_report.md) | 当前明确为“待验收”，不可作为通过签署件 |
| AI 提示词归档 | [验收 Prompt 索引](acceptance_test/prompts/README.md) | 按主题及单条记录归档；人工审核记录仍需逐条完成 |

## 当前基线复验状态

| 项目 | 当前结果 |
| --- | --- |
| 后端隔离工具/纯函数检查 | 旧工作区 `cae1850` 有 37 条通过记录；PR 基线未执行 |
| 前端单元检查 | 旧工作区有 59 条通过记录（9 个测试文件）；PR 基线未执行 |
| 前端生产构建 | 旧工作区构建通过并有大 chunk 提示；PR 基线未构建 |
| 数据库端到端 | PR 基线未测；旧环境账号创建隔离 schema 受阻。未使用 `jit_demo` 或 `jit_test` |
| 性能 | PR 基线未测；用户已同意 10 并发、p95 ≤ 500 ms、错误率 ≤ 1% |
| 预测准确率 | PR 基线未测；用户已同意固定检验集准确率 ≥ 80% |
| 浏览器验收 | PR 基线未测；旧截图不计入当前结果 |

详细证据、历史数据的适用限制和后续步骤见[当前基线复验记录](acceptance_test/2026-12-10-current-baseline.md)。

## AI 来源及采纳统计

| 类型 | 入表用例数 | AI 生成 | AI 生成后人工修改 | 手写 | AI 来源占比 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 单元测试 | 106 | 81 | 20 | 5 | 按单元测试记录 |
| 集成测试 | 156 | 138 | 13 | 5 | 按集成测试记录 |
| 系统测试（历史表） | 29 | 29 | 0 | 0 | 100% |
| 验收测试（历史表） | 30 | 30 | 0 | 0 | 100% |

AI 来源占比只反映最终用例表上的来源标签，不代表人工审核或候选采纳率。由于未完整保留同批 AI 候选、修改和弃用记录，**AI 用例采纳率无法核算**；不推算分母、不填造 40%—70% 数值。统计口径及后续登记格式见[AI 使用审计](ai_usage_audit.md)。

## 目录结构与运行

```text
test/
├── docs/                         # 考核说明及测试规范（只读参考）
├── unit_test/                    # 单元测试代码、覆盖率和复核记录
├── integration_test/             # API/前后端集成用例、脚本与报告
├── system_test/                  # 系统测试计划、历史用例、Bug、性能、报告与 Prompt
├── acceptance_test/              # 验收方案、历史用例、执行证据、遗留评估与 Prompt
├── current-baseline-cases.md     # 当前仓库补充用例（待人工审核与执行）
├── scoring_closeout.md           # 评分项状态与人工收尾清单
└── ai_usage_audit.md             # 来源占比和采纳率口径
```

后端和前端单元测试分别按 `backend/`、`frontend/` 下的项目说明运行。系统/验收写入型场景必须先配置独立测试数据库、专用仓库及凭据；未具备隔离条件时停止相关执行并记录为受阻。

```powershell
# 后端单元测试
cd backend
python -m pytest -q

# 前端单元测试
cd frontend
npm run test:unit
```

## 提交前仍需完成

1. 由需求/验收负责人确认当前交付范围，并逐条映射历史用例或采用补充用例。
2. 提供隔离 MySQL schema/测试账号后执行核心 API 与页面流程。
3. 在同一交付基线上完成 10 并发性能与固定检验集准确率复验。
4. 对 Bug 清单、用例来源、核心断言及残留风险完成真实人工审核。
5. 由测试负责人和验收负责人亲自审核、补充真实姓名/日期/结论并签署。

以上事项完成前，文档状态均为预审材料，不得表述为正式验收通过。
