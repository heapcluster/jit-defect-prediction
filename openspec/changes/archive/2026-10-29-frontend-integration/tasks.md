# frontend-integration — 任务清单

> 已撤回。现行设计与验收见[文档索引](../../../../docs/index.md)。撤回原因见[撤回说明](proposal.md#withdrawal)。

> 提案：[proposal.md](proposal.md) ｜ 设计决策：[design.md](design.md) ｜ 规格：[commit-detail](specs/commit-detail/spec.md)、[frontend-error-envelope](specs/frontend-error-envelope/spec.md)、[risk-list](specs/risk-list/spec.md)、[trend-board](specs/trend-board/spec.md)
> 负责人：frontend 刘帅华 ｜ 创建：2026-10-09
> 关联需求：F2 / F3 / F4
> 状态：原记录为「进行中（4.3/4.4 尚未勾选）」

## 1. 页面实现

- [x] 1.1 风险列表页 `RiskList.vue`：筛选（model_name / min_risk / 时间范围）+ 表格 + 分页 + 点击行跳详情
- [x] 1.2 提交详情页 `CommitDetail.vue`：风险值 + 风险等级标签 + 14 项特征（五维分组）+ explanation 解释条
- [x] 1.3 趋势看板页 `TrendBoard.vue`：粒度切换 + 折线图 + 汇总卡片 + 明细表
- [x] 1.4 ECharts 折线图封装到 `components/`，不在页面里散写

## 2. 三态与错误码

- [x] 2.1 三态齐全：加载中 / 空数据 / 请求失败（空数据不是错误）
- [x] 2.2 错误码按 `docs/web_page/README.md` 第 5 节区分处理（40001 / 40100 / 40400 / 50000）

## 3. 字段核对

- [x] 3.1 每页字段名与 `docs/web_page/README.md` 映射表逐字一致，不改名、不驼峰
- [x] 3.2 风险值由前端 ×100 转百分比；概率字段取 0~1 小数不转字符串

## 4. 联调与交付

- [x] 4.1 历史三页面对接 API-01/02/03（curl 层联调）；当时的 9 张场景截图见 [PR #117](https://github.com/heapcluster/jit-defect-prediction/pull/117)，原仓库截图目录已删除，不代表现行四页验收通过
- [ ] 4.2 API-04 独立联调：`POST /api/predict` 用真实 40 位 commit_hash（阻塞于真实 commit 灌库；seed 占位 `000...001` 仅证明接口通，不作为通过证据）
- [ ] 4.3 提交 PR 并写明关联 change id `frontend-integration`，由非作者审阅合入
- [ ] 4.4 回飞书看板更新任务状态
- [ ] 4.5 浏览器人工冒烟补齐现行四页取证：在 `docs/想到什么取什么/integration_test/report.md` 登记提交号、结果及截图链接，覆盖加载中、空数据和契约错误码（40001/40100/50000）；历史 9 张截图只覆盖旧三页的部分场景

## 测试与验证

### 1. 单元测试

- 覆盖对象：三页面的加载、空数据、错误码分发和日期筛选；测试文件位于 `frontend/tests/`。
- 复现命令：在 `frontend/` 运行 `npm run test:unit`。本节是测试入口，不把历史构建成功写成当前提交的单测通过；当前结果以 CI 为准。
- 正向与边界：列表数据展示、缺失结果与非法参数提示均需有具体断言。当前浏览器取证缺口登记在 `docs/想到什么取什么/integration_test/report.md`。

### 2. 集成测试

- 范围：前端请求封装与 `GET /api/commits`、`GET /api/commits/{hash}`、`GET /api/trends`、`POST /api/predict` 的响应契约。
- 复现步骤：按 `docs/common/local-runbook.md` 起前后端服务，逐一核对正常响应、缺少 `X-API-Key` 的 40100、详情不存在的 40400 和服务错误的 50000。
- 历史联调记录已随旧文档重组移出；当前记录见 `docs/想到什么取什么/integration_test/report.md`，本次文档整理未重新执行联调。

### 3. 验收测试

- 验收依据：`specs/risk-list/spec.md`、`specs/commit-detail/spec.md`、`specs/trend-board/spec.md`、`specs/frontend-error-envelope/spec.md` 的 Scenario。
- 提案结构复现命令：`openspec validate frontend-integration --strict --no-interactive`；页面现场走查按 `docs/web_page/README.md` 的四页清单执行，证据登记到 `docs/想到什么取什么/integration_test/report.md`。

#### 场景覆盖矩阵（实现范围，非现场通过率）

> 下表只记录当时三页的**实现覆盖**，不是现行四页现场通过率。当前浏览器取证见 `docs/想到什么取什么/integration_test/report.md`；历史截图须从 [PR #117](https://github.com/heapcluster/jit-defect-prediction/pull/117) 追溯。

| 场景 | 风险列表 | 提交详情 | 趋势看板 |
|---|---|---|---|
| 加载中 | ✅ 骨架屏 | ✅ 骨架屏 | ✅ loading 占位 |
| 空数据 | ✅ 提示+清空筛选 | ✅ 空态 | ✅ 提示+重置范围 |
| 请求失败 | ✅ 按错误码 | ✅ 按错误码 | ✅ 按错误码 |
| 40001 参数非法 | ✅ 指出参数 | — | ✅ 指出参数 |
| 40100 未鉴权 | ✅ 不重试 | ✅ 不重试 | ✅ 不重试 |
| 40400 不存在 | — | ✅ 返回列表 | — |
| 50000 服务错误 | ✅ 重试 | ✅ 重试 | ✅ 重试 |
| 未预测提交（risk_score=null） | — | ✅ 显示「尚未预测」 | — |

边界 / 异常场景：

| 场景 | 覆盖 |
|---|---|
| 同路由 query 改变（下钻跳转带回新日期） | ✅ 风险列表 watch(route.query) 重查 |
| 同路由 query 移除 | ✅ 清日期 + 重置分页 + 重查 |
| 日期末秒（end 纯日期含当天） | ⏳ 待验证：前端已送纯日期，端到端含当天行为依赖 #62（未合入），未验证 |
| 粒度切换不查询就下钻 | ✅ 下钻用 loadedGranularity（已加载粒度） |
| 并发乱序响应 | ✅ requestId 防过期，粒度与 series 一起提交 |

#### 历史验证清单

- [x] 5.2.1 `npm run build` 通过 —— 判据：exit 0 且输出 `✓ built`
- [x] 5.2.2 `npm run lint` 0 error —— 判据：exit 0 且无 error / warning
- [x] 5.2.3 `openspec validate --changes frontend-integration` 通过 —— 判据：显示 valid
- [x] 5.2.4 前后端联调 —— 判据：带 `X-API-Key` 请求 `GET /api/commits` 返回 `code=0` 且有 `items`；无 key 返回 401

#### 历史执行证据

| 项 | 证据 |
|---|---|
| 提交 | 粒度快照 `d6bc0f4`（业务实现 `94b43b3`；格式 `cbc9f6b`；并发 `77d5e83`） |
| 环境 | Windows 11，Node 24，Python 3.12；cwd=backend 执行 `python -m scripts.seed_dev_data` 生成 SQLite 种子（3 提交/3 特征/3 预测） |
| 命令 | `npm run build` / `npm run lint` / `openspec validate --changes frontend-integration` |
| 结果 | build ✓（<1s）；lint 0 error 0 warning；openspec validate 通过 |
| 联调证据 | `GET /api/commits?page=1&size=3`（`X-API-Key: dev-token-*`）→ `{"code":0,...,"items":[...3 条]}`；无 key → HTTP 401；详情 `GET /api/commits/{hash}`、趋势 `GET /api/trends` 同链路可达 |
| 当前联调记录 | `docs/想到什么取什么/integration_test/report.md`（现为待填索引；历史请求与脱敏响应须从 PR 记录追溯） |

### 4. 非功能验证

- 易用性涉及加载、空数据与错误提示，实景截图只证明已覆盖场景；未取证场景不得算通过。
- 本 change 未登记独立性能测量；页面构建成功不能代替接口性能验收。

### 5. 已知缺口与后续计划

#### 阻断 / 不适用说明

- **阻断（已解除）**：#62（时间范围闭区间语义）已于 2026-10-16 合入，前端送纯日期的端到端含当天行为可验证。
- **范围变更**：`POST /api/predict` 原标注「无页面依赖」，现已在详情页加「重新预测」入口（`postPredict` + 模型下拉），纳入本 change；结果一次性展示（刷新回到默认模型），联调见 docs/想到什么取什么/integration_test/report.md API-04 节。

#### 落地结论与缺口

F2/F3 历史三页面实现与 F4 当时的 API 联调记录可从 [PR #117](https://github.com/heapcluster/jit-defect-prediction/pull/117) 追溯；当前产品为四页。现行四页浏览器验收尚未由本 change 重新取证，待补场景和证据登记到 `docs/想到什么取什么/integration_test/report.md`，不得把旧 9 张截图计作现行验收通过。
