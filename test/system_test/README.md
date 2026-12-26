# 系统测试

**12 月 26 日复验（616b497）**　系统补充用例 18 项，18 项通过。 [本轮证据](../acceptance_test/execution_records/regression/2026-12-26-616b497/README.md) · [逐条截图](../acceptance_test/execution_records/regression/2026-12-26-616b497/截图索引.md)

## 1. 核心交付文件

| 文件                                     | 用途                       |
| ---------------------------------------- | -------------------------- |
| [测试计划](系统测试计划.md)              | 范围、环境、策略和通过条件 |
| [测试用例](系统测试用例.xlsx)            | 29 条原用例及复验结果    |
| [补充用例](../current-baseline-cases.md) | 逐项状态与证据             |
| [缺陷清单](缺陷清单.xlsx)                | 复现、影响和修复状态       |
| [测试总结](系统测试总结报告.md)          | 执行结果、待办和结论       |

- [12 月 24 日复验摘要与证据](execution_records/regression/2026-12-24-9331701/README.md)

## 2. 按功能查阅

| 功能模块         | 用例编号           | 证据目录                   |
| ---------------- | ------------------ | -------------------------- |
| 登录与会话       | ST-01～03          | [login][m1]                |
| 数据存储         | ST-04～06          | [storage][m2]              |
| 数据收集         | ST-07～09          | [collection][m3]           |
| 数据清洗         | ST-10～12、25      | [cleaning][m4]             |
| 模型训练         | ST-13～15          | [training][m5]             |
| 预测与解释       | ST-16～21          | [prediction][m6]           |
| 模型评估         | ST-22～24          | [evaluation][m7]           |
| 浏览器兼容       | ST-N02             | [compatibility][m8]        |
| 性能、安全、恢复 | ST-N01、03、04     | [性能][perf] · [复验][reg] |

[m1]: execution_records/login/README.md
[m2]: execution_records/storage/README.md
[m3]: execution_records/collection/README.md
[m4]: execution_records/cleaning/README.md
[m5]: execution_records/training/README.md
[m6]: execution_records/prediction/README.md
[m7]: execution_records/evaluation/README.md
[m8]: execution_records/compatibility/README.md
[perf]: performance/性能测试报告.md
[reg]: execution_records/regression/README.md

## 3. 测试步骤

1. 准备独立测试环境、两个账号及固定样本。
2. 按用例操作登录、收集、清洗、训练、预测与评估，并核对接口和保存结果。
3. 测试异常输入、账号隔离、浏览器兼容及性能。
4. 登记实际结果和缺陷，修复后按原步骤复验。

## 4. 其他材料

- [执行证据与历次复验](execution_records/README.md)
- [Locust 性能测试](performance/性能测试报告.md)
- [人工审核记录](review/人工修改说明.md)
- [提示词归档](prompts/README.md)
- [考核说明](../docs/软件缺陷预测系统测试考核说明.md)

## 5. 文件名对照

考核说明和历史提示词沿用英文名。按下表查找对应文件。

| 原文件名                            | 当前文件                                       |
| ---                                 | ---                                            |
| `bug_list.xlsx`                     | [缺陷清单.xlsx](缺陷清单.xlsx) · [预览](缺陷清单.md)                 |
| `performance/performance_report.md` | [性能测试报告.md](performance/性能测试报告.md) |
| `review/review_record.md`           | [人工修改说明.md](review/人工修改说明.md)      |
| `summary_report.md`                 | [系统测试总结报告.md](系统测试总结报告.md)     |
| `test_cases.xlsx`                   | [系统测试用例.xlsx](系统测试用例.xlsx) · [预览](系统测试用例.md)         |
| `test_plan.md`                      | [系统测试计划.md](系统测试计划.md)             |
