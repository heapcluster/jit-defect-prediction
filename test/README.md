# 测试交付物工作区

本目录按 `docs/软件缺陷预测系统测试考核说明.md` 的交付物结构组织，先在仓库内创建和维护，后续整体迁移到飞书小组文件夹。

> `test/docs/软件缺陷预测系统测试考核说明.md` 是只读依据，禁止修改。原 PDF 讲义已转换为 `test/docs/` 下的 Markdown，PDF 原件已移除。

## 系统测试与验收交付位置

提交到飞书小组文件夹时，`system_test/`、`acceptance_test/` 与组员负责的 `unit_test/`、`integration_test/` 平级。本说明放在小组文件夹根目录。考核及提交要求见[考核说明](docs/软件缺陷预测系统测试考核说明.md)第 4.3、5.3 和 8 节。

### 系统测试

[系统测试说明](system_test/README.md)集中列出测试范围、操作顺序、工具和证据入口。

| 交付物 | 文件或目录 | 当前状态 |
| --- | --- | --- |
| 系统测试计划 | [test_plan.md](system_test/test_plan.md) | 已整理范围和环境，人工策略与风险待填写 |
| 系统测试用例 | [test_cases.xlsx](system_test/test_cases.xlsx) | 已录入 29 项、执行状态和可核实的来源 |
| Bug 清单 | [bug_list.xlsx](system_test/bug_list.xlsx) | 按编号记录复现步骤、实际结果、当前状态及证据 |
| 性能测试报告 | [performance/performance_report.md](system_test/performance/performance_report.md) | 已归档性能冒烟、Locust 两档报告与截图，组内性能门槛待确认 |
| 系统测试总结 | [summary_report.md](system_test/summary_report.md) | 汇总系统用例及遗留问题，正式结论由负责人填写 |
| 系统执行证据 | [执行证据索引](system_test/execution_records/README.md) | 原始日志、复现样本、缺陷和复测截图已按日期放置 |
| 提示词归档 | [prompts/](system_test/prompts/) | 已归档可核实的提示词，原消息日期、其他提示词和人工审核记录待核对 |

### 验收测试

[验收测试说明](acceptance_test/README.md)集中列出验收路径、判定条件、待确认项和交付文件。

| 交付物 | 文件或目录 | 当前状态 |
| --- | --- | --- |
| 验收测试方案 | [acceptance_plan.md](acceptance_test/acceptance_plan.md) | 已整理范围和考核条件，验收人、正式检验集及门槛待确认 |
| 验收测试用例 | [acceptance_cases.xlsx](acceptance_test/acceptance_cases.xlsx) | 已录入 30 项及来源，阶段状态和正式判定见各自列 |
| 需求追溯 | [requirements_trace.md](acceptance_test/requirements_trace.md) | 在候选版本中定位条款及需要补验的范围 |
| 验收执行证据 | [execution_records/](acceptance_test/execution_records/README.md) | 现有截图、导出文件和任务记录已归档，缺失证据按用例补齐 |
| 缺陷遗留评估 | [defect_residual.md](acceptance_test/defect_residual.md) | 已归集缺陷、影响、证据和复测要求，负责人及修复提交待登记 |
| 验收测试总结 | [acceptance_report.md](acceptance_test/acceptance_report.md) | 按类别汇总已验证和待验证项目，验收人填写正式结论 |
| 提示词归档 | [prompts/](acceptance_test/prompts/) | 已归档可核实的提示词，原消息日期、其他提示词和人工审核记录待核对 |

## 目录结构

```text
test/
├── README.md                 # 本文件：总体说明、AI 使用统计、运行说明
├── docs/                     # 只读依据与由 PDF 转换的讲义 Markdown
│   ├── 软件缺陷预测系统测试考核说明.md  # 只读，禁止修改
│   ├── 单元测试.md
│   ├── 集成测试.md
│   ├── 功能测试.md
│   ├── 性能测试.md
│   └── 安全性测试.md
├── unit_test/                # 单元测试（25 分）
│   ├── README.md             # 单元测试说明
│   ├── tests/                # 测试代码，文件头含 AI 来源标注
│   ├── coverage_report/      # 覆盖率报告
│   ├── review_record.md      # 人工审核与复核记录
│   └── prompts/              # AI 提示词归档
├── integration_test/         # 集成测试（25 分）
│   ├── postman/              # Postman Collection
│   ├── scripts/              # 编程式测试脚本
│   ├── report.md             # 接口测试报告
│   ├── screenshots/          # 联调截图
│   └── prompts/              # AI 提示词归档
├── system_test/              # 系统测试（30 分）
│   ├── test_plan.md          # 测试计划（人工撰写）
│   ├── test_cases.xlsx       # 测试用例表（含「来源」列）
│   ├── bug_list.xlsx         # Bug 清单（含「来源」列）
│   ├── performance/          # 性能测试报告与截图
│   ├── summary_report.md     # 测试总结报告（人工撰写）
│   └── prompts/              # AI 提示词归档
└── acceptance_test/          # 验收测试（20 分）
    ├── acceptance_plan.md    # 验收方案（人工撰写）
    ├── acceptance_cases.xlsx # 验收用例表（含「来源」列）
    ├── defect_residual.md    # 缺陷遗留评估报告
    ├── acceptance_report.md  # 验收总结报告（人工撰写）
    ├── execution_records/    # 执行记录（截图/录屏）
    └── prompts/              # AI 提示词归档
```

## 测试类型与权重

| 测试类型 | 权重 | 核心目标 |
|---|---|---|
| 单元测试 | 25% | 后端核心算法/逻辑与前端纯函数工具的正确性 |
| 集成测试 | 25% | 前后端接口契约与模块间协作 |
| 系统测试 | 30% | 端到端业务流程与非功能质量 |
| 验收测试 | 20% | 从用户视角确认系统可交付 |

## 测试用例及来源统计

| 测试类型 | 用例总数 | AI 生成 | AI 生成-人工修改 | 手写 |
|---|---:|---:|---:|---:|
| 单元测试 | 106 | 81 | 20 | 5 |
| 集成测试 | 156 | 138 | 13 | 5 |
| 系统测试 | 29 | 29 | 0 | 0 |
| 验收测试 | 30 | 30 | 0 | 0 |

使用的 AI 工具包括 CodeBuddy（Claude Opus 6）和 ChatGPT（Codex）。

AI 辅助说明：单元测试的用例骨架和假数据是用 AI 生成的，关键断言已经人工逐条对着源码核过并改好，过程记在 `test/unit_test/review_record.md`；提示词按模块存在 `test/unit_test/prompts/`。这台机器离线装不上 pytest-cov，覆盖率报告是用 Python 自带的工具统计的。

集成测试的用例来源与人工复核见[集成测试说明](integration_test/README.md)。系统及验收测试使用 AI 辅助整理用例、复测脚本与证据，人工执行情况按各自证据索引登记。

## 来源标注要求

所有测试用例必须标注来源之一：

- `[AI生成]`
- `[AI生成-人工修改]`
- `[手写]`

提示词统一归档到各类测试的 `prompts/` 目录，格式遵循考核说明 §6.2。

## 运行说明

```powershell
# 后端单元测试
cd backend
python -m pytest -q

# 前端单元测试
cd frontend
npm run test:unit
```

系统测试、集成测试与验收测试的执行记录和截图放入对应目录。

系统与验收测试的复验版本、人员分工、需要补交的证据见[收尾交接](acceptance_test/verification_handoff.md)。

2026-12-09 已按合入后的主分支重新验证。查看[本轮补测及原始证据](acceptance_test/2026-12-09-post-merge.md)、[系统用例统计](system_test/summary_report.md)和[验收用例统计](acceptance_test/acceptance_report.md)。

12 月 10 日补测了正式准确性与干净部署场景。查看 [AT-15 和 AT-17 实测](acceptance_test/2026-12-10-at15-at17.md)。

五项缺陷修复后均复验通过，最新结果见[修复回归记录](acceptance_test/2026-12-10-defect-regression.md)。
