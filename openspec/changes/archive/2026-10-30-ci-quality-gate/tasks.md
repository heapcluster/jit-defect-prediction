# ci-quality-gate — 任务清单

> 已撤回。现行设计与验收见[文档索引](../../../../docs/index.md)。撤回原因见[撤回说明](proposal.md#withdrawal)。

> 提案：[proposal.md](proposal.md) ｜ 设计决策：[design.md](design.md) ｜ 规格：[ci-quality-gate](specs/ci-quality-gate/spec.md)
> 负责人：repo 苏哲勋 ｜ 创建：2026-10-16
> 关联需求：无（工程化）
> 状态：原记录为「进行中」

> 历史核对：本清单记录 2026-10 的 #72/#92 实施过程；`infra/ci-validation.md` 与 `infra/ci.md` 已删除，当前流程以 [ci.yml](../../../../.github/workflows/ci.yml) 和 [CI 范围选择器](../../../../.github/ci/ci_scope.py) 为准。原运行结果可从 [#92 Actions 记录](https://github.com/heapcluster/jit-defect-prediction/actions/runs/39958442585) 追溯，不能视为当前提交的 CI 结果。现行工作流已按目录选择测试，纯文档改动走轻量检查；旧“所有阶段每次必跑”的描述仅是历史。

## 1. 流水线与交付

- [x] 1.1 顺序质量检查 — 交付 [ci.yml](../../../../.github/workflows/ci.yml)，顺序配置 lint/test/build；首轮 lint 失败即 CI failure，后续跳过，历史运行见 [#92 Actions 记录](https://github.com/heapcluster/jit-defect-prediction/actions/runs/39958442585)。
- [x] 1.2 防回退验证 — 交付静态约束测试，见[现存文件](../../../../.github/ci/tests/test_ci_contract.py)，当时 8 条 unittest 通过，actionlint 无错误；当前结论需重跑。
- [x] 1.3 跨线交付 — 向 backend/frontend/model 三线交付 PR #72 的 `CI` 日志，失败定位到阶段；历史运行见 [#92 Actions 记录](https://github.com/heapcluster/jit-defect-prediction/actions/runs/39958442585)，不代修业务代码。
- [x] 1.4 模型线 lint 清理 — 对 `data_model/` 存量规则逐项修复，不新增忽略项；本地 `ruff check backend data_model infra` 为 0，`python -m pytest data_model/tests infra/tests -q` 全绿（1 条既有 skip）；[#92 run 39958442585](https://github.com/heapcluster/jit-defect-prediction/actions/runs/39958442585) 完整 CI success。

## 2. GitHub 门禁

- [x] 2.1 创建独立 PR 并观察首次运行 — PR #72 与失败原因见 [PR 记录](https://github.com/heapcluster/jit-defect-prediction/pull/72)，未称首跑全绿。
- [ ] 2.2 复核 main 当前必需检查配置 — 此项原计划已过时；须读取当前 ruleset 与最新 main CI 运行记录，再记录证据并决定是否勾选。

## 测试与验证

### 1. 单元测试

| 项 | 内容 |
|---|---|
| 覆盖对象 | CI job 名称、阶段顺序、失败不忽略、触发、安全、action SHA、已存在测试入口 |
| 测试文件 | [现存 CI 契约测试](../../../../.github/ci/tests/test_ci_contract.py) |
| 命令 | 仓库根执行 `python -m unittest discover -s infra/tests -p 'test_*.py' -v` |
| 正向 / 边界 | 单 job + lint→test→build；禁止 continue-on-error/忽略失败，后端套件无条件执行 |
| 用例数与结果 | 当时 8/8 passed；actionlint exit 0；当前结果未重跑 |

### 2. 集成测试

| 项 | 内容 |
|---|---|
| 范围 | GitHub runner + 前端 lock / `data_model/environment.yml` + 现有 lint/pytest/build |
| 命令 | `gh pr checks <本 PR 编号> --repo heapcluster/jit-defect-prediction`；`gh run view <run-id> --log-failed` |
| 关键断言 | spec「正常运行」「任一步失败」「已有套件」；失败阶段非零、后续阶段不执行 |
| 用例数与结果 | 首次 PR run failure，lint 失败传播成立；最新 #92 run 39958442585 的 lint/test/build 全部 success，见验证记录 |
| 证据 | [#92 Actions 历史记录](https://github.com/heapcluster/jit-defect-prediction/actions/runs/39958442585)；当前 CI 待补 |

### 3. 验收测试

| 项 | 内容 |
|---|---|
| 依据 | [spec.md](specs/ci-quality-gate/spec.md) 全部 Scenario |
| 命令 / 步骤 | `gh api repos/heapcluster/jit-defect-prediction/rulesets/23522853`；核 `required_status_checks` 为 `CI`，其余保护不变；核 PR 检查和合并状态 |
| 用例数与结果 | 提前配置的 CI 必需项已暂撤，原三条保护回读不变；正式启用和成功放行待 #72 全绿合入/活动 PR 同步后验证，不造故障提交、不自审合并 |
| 证据 | 当前 ruleset 回读与 main CI 运行链接待补 |

### 4. 非功能验证

| 维度 | 是否触及 | 命令 / 证据 |
|---|---|---|
| 性能 | 是 | 前端 npm 缓存、完整 conda 环境与 60 分钟超时；实际耗时待新 run 验证，不伪造提速数据 |
| 安全 | 是 | 上述 unittest 曾检查只读权限、无业务 secrets、禁持久凭据与 action SHA；现行需重跑 |
| 可靠 | 是 | unittest + 首轮真实失败传播；中止/未上报应由必需检查阻断 |
| 易用 | 是 | `gh pr checks <PR>` 可定位阶段；当前检查范围见 [CI 范围选择器](../../../../.github/ci/ci_scope.py) |

### 5. 已知缺口与后续计划

| 缺口 | 原因 | 归属 | 计划时间 |
|---|---|---|---|
| main 合入后 push 的成功运行尚未验证 | #92 head 的最新 PR run 已完整 success，但尚未合入 main | repo 苏哲勋 + model 线 | 非作者审阅并合入 main 后 |
| 正式必需门禁尚未启用 | 已撤回提前设置，避免无工作流的旧 PR 永久等待 | repo 苏哲勋 | 本 PR 全绿并合入 main、活动 PR 同步后 |
| main 无前端/模型测试入口 | 对应测试尚在其他未合入分支，未将 skipped 说成 passed | frontend / model 各线 | 对应测试 PR 合入时自动接入 |
| 模型线存量 lint | 本地及 #92 Linux runner 均已清零，无新增忽略项 | model 线 + repo 苏哲勋 | 已完成；后续改动继续受 CI 检查 |
| 浏览器 E2E 与真实数据训练未执行 | 不属于本 CI 工程化范围，不等于业务验收完成 | 各业务线 | 后续里程碑 |

结论：#72 的 CI 工作流已进入 main；#92 已修复依赖清单失配并清理模型 lint，PR 最新完整运行 success。main CI 必需项仍未重新启用；待非作者审阅合入 main、活动 PR 同步后正式启用，不回头重排其他存量 change。
