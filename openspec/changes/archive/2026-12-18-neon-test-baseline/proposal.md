# neon-test-baseline — 测试基线取证与执行边界

> 已归档。现行设计与验收见[文档索引](../../../../docs/index.md)。 本记录于 2026-12-18 收入历史档案，原任务进度和验证结论见[任务清单](tasks.md)。

## Why

课程测试考核要求四类测试都有**当前提交**的真实证据（见 `docs/README.md`），但仓库里集成 / 系统 / 验收三条线的执行记录仍停留在模板占位：`docs/README.md` 五条场景全是「待填 / 未执行」，系统测试计划与验收报告未产出，接口清单也没有与代码逐条对齐的版本。

本轮（2026-11-10，neon 承接集成 / 系统 / 验收测试）先解决**取证前提**问题：把「测什么、怎么测、哪些测不了」写清楚，避免后续用清单或计划冒充通过结果；同时把已经能执行的部分（前端契约测试、端点静态核对）落成可复现证据。

## What Changes

- 新增 `docs/想到什么取什么/integration_test/endpoint_inventory.md`：11 个真实端点的参数、错误码、成功字段与四类场景用例设计，并单列 6 处「文档与代码不一致」和 2 处规格缺口。
- 新增环境能力核查与执行边界说明：已执行项的真实结果、未执行项与阻断原因、解除条件，落在 `docs/想到什么取什么/README.md`。
- 将 AI 生成用例的 Prompt 与人工复核状态记录在 `docs/想到什么取什么/integration_test/prompts/`（现有 `integration_api_cases_01.md`、`integration_api_cases_02.md`）。
- 新增 `test-evidence` change delta：把「清单来源、执行记录、不得以文档冒充实测」写成待验收 Requirement；归档前不称为活规格。
- 更新 `docs/README.md`：登记 2026-11-15（`2734c1b`）的实测结果与环境，35 条中 34 通过、1 条失败并定位到图集产物缺失。
- 新增三个可复跑脚本（**不改业务代码**）：`backend/scripts/integration_cases.py`（11 端点四类场景 35 条）、`backend/scripts/perf_loop.py`（100 次预测分位数，对应 `nfr-evidence` 性能要求）、`backend/scripts/security_cases.py`（鉴权/畸形参数/模型不可用，对应安全要求），执行记录统一存于 `docs/想到什么取什么/integration_test/execution_records/`。
- 新增 `docs/README.md`（35 条逐条结果）与 `docs/想到什么取什么/system_test/execution_records/`（四页面 + 两种异常态截图、系统测试执行记录）。

## 不做什么

- 不安装 / 升级 Python、不放开 `pytest.ini`、不改 `backend/.env`、不下载数据集或权重（本机缺后端运行时，安装属任务明令禁止的动作）。
- 不新增当前环境无法收集的后端 pytest 用例：本机连 `import app.main` 都无法完成，提交未经收集验证的用例只会把失败推给 CI。
- 不代写系统测试计划 / 总结、验收方案 / 报告（AI-R5），也不在飞书看板或 GitHub Issue 上补造状态。
- 不直接修 `docs/api/` 的 6 处偏差：改契约需另行评审并将影响前端断言，本轮只登记候选项。

## Capabilities

### New Capabilities

- [test-evidence](specs/test-evidence/spec.md)

### Modified Capabilities

无。

- `test-evidence`（新增）：测试清单来源、执行记录与执行边界的记录规则。
- 关联但本轮不改动：`nfr-evidence`（非功能脚本缺失，另立 change 处理）、`query-api` / `predict-api` / `ui`（偏差项待裁定）。

## Impact

- 文档：`docs/common/` 新增 3 份、修改 1 份；`docs/README.md` 导航补 2 行。
- OpenSpec：新增 `changes/neon-test-baseline/`，并在 `changes/README.md` 活跃 change 表登记。
- 代码：**业务代码零改动**。仅在 `backend/scripts/` 新增测试脚本，不进 `pytest` 收集（`testpaths=tests`），不改变接口行为；`backend/tests`、`frontend/src`、`data_model/` 均未触碰。CI 会因 `backend/` 路径被判为需跑后端测试，现有 254 条用例全部通过（本地实测）。
- 后续依赖：`缺权重`、`空库`、`失败恢复` 三类异常已由脚本覆盖（13/13）；系统测试计划/总结、验收方案/报告待 neon 本人复核签字；两个 tabnet 模型仍受 #222 限制。
