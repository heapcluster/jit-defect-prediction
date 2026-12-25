# 验收需求追溯

基线：`cae1850d7a07f35cac258660cddd9992835d9e32`。现行验收映射优先参考当前仓库可访问的功能说明和 API 文档。下表将“源码/API 文档可追溯”与“需求负责人确认”分开；有实现不等于已经取得正式需求验收，也不等于用例执行通过。

## 当前基线需求与用例映射

| 当前功能/质量要求 | 可访问需求或接口依据 | 当前基线用例 | 验收/执行状态 |
| --- | --- | --- | --- |
| 健康与就绪状态 | [健康 API](../../docs/api/health.md)、[本地运行说明](../../docs/common/local-runbook.md) | CBS-ST-01、CBS-AT-01 | 需求负责人确认后执行；接口端到端未测 |
| API Key 认证 | [API 总览](../../docs/api/README.md)、`backend/app/auth.py` | CBS-ST-02、CBS-ST-03、CBS-AT-02、CBS-AT-11 | 源码可核对；安全边界待负责人确认并实测 |
| Git 提交同步和任务状态 | [同步功能说明](../../docs/function_point/sync.md)、[同步 API](../../docs/api/sync.md) | CBS-ST-10、CBS-AT-03 | DB 权限受阻，未执行 |
| 风险列表及分页/筛选 | [提交 API](../../docs/api/commits.md)、`backend/app/api/commits.py` | CBS-ST-04、CBS-ST-05、CBS-ST-07、CBS-AT-05 | DB 权限受阻，未执行 |
| 提交详情 | [提交风险预测说明](../../docs/function_point/predict.md)、[提交 API](../../docs/api/commits.md) | CBS-ST-06、CBS-AT-06 | DB 权限受阻，未执行 |
| 单条预测及模型选择 | [预测功能说明](../../docs/function_point/predict.md)、[预测 API](../../docs/api/predict.md) | CBS-ST-08、CBS-ST-09、CBS-AT-04 | 当前模型、隔离 DB 和输入样本须冻结后执行 |
| 趋势查询 | [趋势功能说明](../../docs/function_point/trends.md)、[趋势 API](../../docs/api/trends.md) | CBS-ST-11、CBS-AT-07 | DB 权限受阻，未执行 |
| 模型列表、指标及受保护图表 | [模型表现看板](../../docs/function_point/model_performance.md)、[模型 API](../../docs/api/models.md)、[图表 API](../../docs/api/figures.md) | CBS-ST-12、CBS-AT-08 | 当前基线浏览器与数据库验收未完成 |
| 性能门槛 | 本轮补充验收标准（用户已同意）：10 并发、核心请求 p95 ≤ 500 ms、错误率 ≤ 1% | CBS-ST-13、CBS-AT-10 | 已实测达标：10 并发 534 请求、0 失败、核心接口 p95 23–36 ms、聚合 66 ms（见[2026-12-25 复验记录](execution_records/2026-12-25-current-baseline/复验记录.md)）；负载场景是否作为正式门槛证据待负责人确认 |
| 模型准确率门槛 | 本轮补充验收标准（用户已同意）：固定检验集准确率 ≥ 80% | CBS-AT-09 | 当前基线未测；模型、检验集、标签来源待冻结（仓库缺 `data_init.sql`、`xgb_v1.pkl`） |
| 文档及版本一致性 | [部署/运行说明](../../docs/common/local-runbook.md)、[测试考核说明](../docs/软件缺陷预测系统测试考核说明.md) | CBS-AT-01、CBS-AT-12 | 9 个关键文档/用例路径已通过文件级核对（`cbs_api_probe2.json`）；负责人已落署名，运行说明对应目标 commit 仍待确认 |

`current-baseline-cases.md` 为当前补充用例的完整步骤、预期结果、优先级、来源和状态。它们标记为 `[AI生成]`，核心断言已按该文件人工复核栏完成审核；执行状态和证据仍逐条补充，未执行用例不得作为通过证据。

## 历史需求映射的使用限制

历史 `acceptance_cases.xlsx` 中的编号曾引用功能点 00–06、`docs/index.md` 等内容；这些旧文件在当前检出中无法直接核对。下表按历史主题保留查找入口，不能证明历史需求在当前版本仍适用，也不能证明当前功能满足了历史条款。

| 历史需求主题 | 当前可访问的近似入口 | 处理方式 |
| --- | --- | --- |
| 登录、多用户与账号隔离 | [项目需求](../../docs/common/project-requirements.md)、[当前鉴权源码](../../backend/app/auth.py) | 当前使用固定 API Key；历史多用户场景应由负责人确认是否适用 |
| 数据存储 | [数据库文档目录](../../docs/database/)、[本地运行说明](../../docs/common/local-runbook.md) | 结构以当前 ORM/数据库文档为准；隔离数据库尚未建立 |
| 数据收集 | [同步功能](../../docs/function_point/sync.md)、[同步 API](../../docs/api/sync.md) | 当前描述的是 Git 提交同步，不能等同旧上传/采集需求 |
| 数据清洗 | [数据链路说明](../../docs/common/data-pipeline.md) | 历史清洗规则缺少原始需求文件；适用性待确认 |
| 模型训练 | [模型表现功能](../../docs/function_point/model_performance.md) | 当前文档关注已交付模型与表现；历史网页训练流程须先确认是否属于当前范围 |
| 模型预测与解释 | [预测功能](../../docs/function_point/predict.md)、[预测 API](../../docs/api/predict.md) | 可作为当前风险预测的追溯入口；按当前模型接口验证 |
| 性能评估与趋势 | [模型表现](../../docs/function_point/model_performance.md)、[趋势分析](../../docs/function_point/trends.md) | 历史模型/数据集性能结论不可直接移用 |
| 测试考核 | [考核说明](../docs/软件缺陷预测系统测试考核说明.md)、[评分收尾清单](../scoring_closeout.md) | 本轮按当前补充门槛复验并保留人工签署要求 |

需求负责人确认栏：确认人：苏哲勋；确认日期：2026-12-25。纳入/排除意见以逐条审核记录与用例表状态为准；历史用例只作为参考，不计当前验收的分母或通过数。
