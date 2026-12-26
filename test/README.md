# JIT 缺陷预测系统 · 测试交付物

项目使用 Vue 3、FastAPI 和 MySQL。测试要求见 [考核说明][rubric]。

**12 月 26 日复验（616b497）**　三浏览器主流程、准确率和性能均已复验。本地 Git 收集与源码定位通过，公开 GitHub 分支请求返回 503。 [本轮证据](acceptance_test/execution_records/regression/2026-12-26-616b497/README.md) · [逐条截图](acceptance_test/execution_records/regression/2026-12-26-616b497/截图索引.md)

## 1. 测试目录

| 测试类型 | 入口                  | 主要材料                 |
| -------- | --------------------- | ------------------------ |
| 单元测试 | [unit_test][u]        | 测试代码、覆盖率报告     |
| 集成测试 | [integration_test][i] | 接口测试、脚本、联调记录 |
| 系统测试 | [system_test][s]      | 计划、用例、缺陷、性能   |
| 验收测试 | [acceptance_test][a]  | 方案、用例、证据、总结   |

各测试目录的 README 提供文件导航。系统与验收的证据按功能模块或验收类别分类，历次完整执行记录统一保存在 regression 中。

## 2. 用例与复验结果

| 用例表 | 数量 | 通过 | 部分通过 | 受阻 |
| --- | ---: | ---: | ---: | ---: |
| [系统测试](system_test/系统测试用例.xlsx) | 29 | 29 | 0 | 0 |
| [验收测试](acceptance_test/验收测试用例.xlsx) | 30 | 30 | 0 | 0 |
| [系统补充用例][baseline] | 18 | 18 | 0 | 0 |
| [验收补充用例][baseline] | 15 | 15 | 0 | 0 |

原用例表汇总了历次执行和本轮补测。补充用例按当前交付范围检查，按本地 Git 镜像核验收集和定位。两组用例有重叠，分表统计。

- [性能报告](system_test/performance/性能测试报告.md) · [系统总结](system_test/系统测试总结报告.md) · [验收总结](acceptance_test/验收测试总结报告.md)
- [原始复验记录](acceptance_test/execution_records/2026-12-25-current-baseline/复验记录.md) · [交付核对清单][closeout]

## 3. 来源及人工审核

| 测试类型       | 用例总数 | AI 生成 | AI 生成后人工修改 | 手写 |
| -------------- | -------: | ------: | ----------------: | ---: |
| 系统测试历史表 | 29       | 29      | 0                 | 0    |
| 验收测试历史表 | 30       | 30      | 0                 | 0    |

系统、验收各有 67 条历史提示词及审核记录。本轮另归档复验与整理要求。工具为 ChatGPT（Codex）和 CodeBuddy（Claude Opus 6）。AI 来源占比由表内标注统计，候选集不完整，采纳率暂无可靠分母。详细记录见 [AI 使用审计][audit]。

## 4. 复核入口

先查[需求追溯](acceptance_test/需求追溯表.md)，再按编号查[执行截图](acceptance_test/execution_records/regression/2026-12-26-616b497/截图索引.md)。验收结论由负责人根据实际证据签署。

[rubric]: docs/软件缺陷预测系统测试考核说明.md
[u]: unit_test/单元测试说明.md
[i]: integration_test/README.md
[s]: system_test/README.md
[a]: acceptance_test/README.md
[recheck]: acceptance_test/execution_records/regression/2026-12-10-current-baseline.md
[baseline]: current-baseline-cases.md
[closeout]: scoring_closeout.md
[audit]: ai_usage_audit.md
