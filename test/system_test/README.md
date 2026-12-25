# 系统测试说明

本目录存放系统测试的用例、执行证据、缺陷清单和报告。系统测试检查用户在页面上的操作能否经过后端、数据库和模型服务走完，也检查异常输入、浏览器兼容性、账号隔离和性能。考核要求见[测试考核说明第 4 节](../docs/软件缺陷预测系统测试考核说明.md)。

## 测试范围与当前结果

| 范围 | 用例编号 | 主要检查内容 |
| --- | --- | --- |
| 登录、会话和存储 | ST-01～ST-06 | 登录退出、刷新恢复、按账号隔离、保存与下载 |
| 数据收集 | ST-07～ST-09 | 公开仓库收集、异常平台、同源覆盖和时间窗 |
| 清洗与训练 | ST-10～ST-15、ST-25 | 输入校验、去重、训练、数据切分和取消任务 |
| 预测、解释与评估 | ST-16～ST-24 | 预测结果、阈值、解释、图表、导出与历史 |
| 非功能 | ST-N01～ST-N04 | 负载、三浏览器、身份和数据安全、页面恢复 |

共 29 条用例，当前 **27 条通过、2 条部分通过**。ST-N01 已取得 Locust 负载数据，仍需确认目标环境的性能门槛；ST-N04 已验证多种恢复和重试操作，启动任务后立即切页仍需复验。数据、版本及遗留问题以[系统测试总结](summary_report.md)和[用例表](test_cases.xlsx)为准，不能把“部分通过”记成“通过”。

2026-12-25 在新建隔离库 `jit_verify_20261225` 上对[当前基线补充用例](../current-baseline-cases.md)完成了一轮 API/文件级与性能实测：CBS API 级 20 条全部通过，10 并发只读核心请求 534 次、0 失败、核心接口 p95 23–36 ms、聚合 66 ms，满足 p95 ≤ 500 ms 与错误率 ≤ 1%。该轮为 API/文件级与性能实测，不等同于页面 UI 走查，也不改变上述历史用例统计；原始日志与逐条结果见[2026-12-25 复验记录](../acceptance_test/execution_records/2026-12-25-current-baseline/复验记录.md)与[性能报告](performance/performance_report.md)。

## 怎么执行和复核

1. 在[测试计划](test_plan.md)中核对版本、环境、测试账号和样本。使用独立测试库，准备两个账号，避免把测试数据写进日常使用的库。
2. 打开前端页面，按[用例表](test_cases.xlsx)逐条操作。先用账号 A、B 检查记录能否隔离，再按收集、清洗、训练、预测、解释、评估的顺序走主流程。
3. 每个功能同时检查正常输入、错误输入和边界情况。页面结果要与接口响应、数据库或导出文件核对；遇到失败，保留输入、实际提示和对应版本。
4. 运行[Locust 脚本](performance/locustfile.py)并保存并发数、响应时间、吞吐量和错误率；分别用 Chrome、Edge、Firefox 走查关键页面；检查登录失效、跨账号访问、危险输入和上传限制。
5. 把实际结果、日期和证据路径填回用例表。缺陷登记到[Bug 清单](bug_list.xlsx)，修复后使用原输入重测，记录修复版本和新证据。

已完成的具体步骤和结果见[首轮执行记录](2026-12-04-execution.md)、[合入后回归](../acceptance_test/2026-12-09-post-merge.md)、[缺陷修复复验](../acceptance_test/2026-12-10-defect-regression.md)及[2026-12-25 当前工作区隔离库复验](../acceptance_test/execution_records/2026-12-25-current-baseline/复验记录.md)。这些记录对应不同版本，引用数据时应写明版本。

## 使用的工具

| 工具 | 用途 | 记录位置 |
| --- | --- | --- |
| 浏览器（Chrome、Edge、Firefox） | 操作页面、核对显示和错误提示、检查兼容性 | [执行证据索引](execution_records/README.md) |
| FastAPI 接口和 HTTP 请求工具 | 核对页面操作对应的响应、异常码及账号权限 | [执行证据索引](execution_records/README.md) |
| 独立 MySQL／SQLite 测试环境、本地 Git 样本 | 验证保存、隔离、收集和模型链路 | [测试计划](test_plan.md) |
| Locust | 对核心请求进行并发测试 | [性能报告](performance/performance_report.md) |
| Excel／CSV 与截图 | 核对输入输出、登记用例和复现缺陷 | [用例表](test_cases.xlsx)、[Bug 清单](bug_list.xlsx) |

## 交付文件

| 文件 | 内容 |
| --- | --- |
| [test_plan.md](test_plan.md) | 测试范围、策略、环境、资源和风险；负责人核定相关判断 |
| [test_cases.xlsx](test_cases.xlsx) · [网页可读预览](test_cases.md) | 29 条用例的前置条件、步骤、预期、实际结果、状态与来源 |
| [bug_list.xlsx](bug_list.xlsx) · [网页可读预览](bug_list.md) | 缺陷编号、复现、证据、处理与复测 |
| [performance/](performance/performance_report.md) | Locust 原始结果、截图与指标分析 |
| [execution_records/](execution_records/README.md) | 按日期保存的截图、样本和接口记录 |
| [summary_report.md](summary_report.md) | 用例统计、缺陷和待判定项；正式结论由负责人填写 |
| [prompts/](prompts/system_cases_01.md) | 用例、执行和分析中使用的提示词归档 |

用例来源按考核要求在表格中逐条标注。用例设计与实测记录应分开看：来源标注说明初稿如何形成，执行状态必须由实际操作和证据支持。系统测试计划、风险判断与最终发布建议由测试负责人亲自确认。
