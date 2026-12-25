# JIT 缺陷预测系统 · 测试交付物

项目使用 Vue 3、FastAPI 和 MySQL。测试要求见 [考核说明][rubric]。

**12 月 24 日复验（9331701）**　独立数据库已就绪，公开仓库采集受限流阻塞，正式验收待签署。查阅[系统总结](system_test/系统测试总结报告.md)、[验收结论](acceptance_test/验收测试总结报告.md)和[复验记录](system_test/execution_records/regression/2026-12-24-9331701/README.md)。

## 1. 测试目录

| 测试类型 | 入口                  | 主要材料                 |
| -------- | --------------------- | ------------------------ |
| 单元测试 | [unit_test][u]        | 测试代码、覆盖率报告     |
| 集成测试 | [integration_test][i] | 接口测试、脚本、联调记录 |
| 系统测试 | [system_test][s]      | 计划、用例、缺陷、性能   |
| 验收测试 | [acceptance_test][a]  | 方案、用例、证据、总结   |

各测试目录的 README 提供文件导航。系统与验收的证据按功能模块或验收类别分类，历次完整执行记录统一保存在 regression 中。

## 2. 历史测试与复验状态

| 项目              | 历史结果             |
| ----------------- | -------------------- |
| 系统测试（29 条） | 27 通过、2 部分通过  |
| 验收测试（30 条） | 29 通过、1 待确认    |
| 后端独立工具检查  | 37 条通过            |
| 前端单元检查      | 59 条通过            |
| 前端生产构建      | 通过（有大文件提示） |

后端、前端及构建三项来自 `cae1850d` 的复验。该轮数据库全链路因隔离库权限受阻，浏览器、10 并发性能及固定检验集准确率尚未复验。

- [历史复验记录][recheck]
- [补充用例与逐项结果][baseline]
- [12 月 10 日核对清单][closeout]

## 3. 来源及人工审核

| 测试类型       | 用例总数 | AI 生成 | AI 生成后人工修改 | 手写 |
| -------------- | -------: | ------: | ----------------: | ---: |
| 系统测试历史表 | 29       | 29      | 0                 | 0    |
| 验收测试历史表 | 30       | 30      | 0                 | 0    |

系统、验收各归档 67 条提示词，均有人工审核记录。工具为 ChatGPT（Codex）和 CodeBuddy（Claude Opus 6）。AI 来源占比由表内标注统计，候选集不完整，采纳率暂无可靠分母。详细记录见 [AI 使用审计][audit]。

## 4. 运行与提交

1. 单元测试见[单元测试说明](unit_test/单元测试说明.md)，集成测试见[集成测试报告](integration_test/集成测试报告.md)。
2. 系统与验收测试先准备隔离数据库、专用账号和固定样本，再按各自用例操作。
3. 复验目标版本，核对需求覆盖、缺陷状态、10 并发性能以及固定检验集准确率。
4. 测试与验收负责人审阅实际结果，填写结论和签署日期。

[rubric]: docs/软件缺陷预测系统测试考核说明.md
[u]: unit_test/单元测试说明.md
[i]: integration_test/README.md
[s]: system_test/README.md
[a]: acceptance_test/README.md
[recheck]: acceptance_test/execution_records/regression/2026-12-10-current-baseline.md
[baseline]: current-baseline-cases.md
[closeout]: scoring_closeout.md
[audit]: ai_usage_audit.md
