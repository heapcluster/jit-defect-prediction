# 测试交付物工作区

本目录按 `docs/软件缺陷预测系统测试考核说明.md` 的交付物结构组织，先在仓库内创建和维护，后续整体迁移到飞书小组文件夹。

> `test/docs/软件缺陷预测系统测试考核说明.md` 是只读依据，禁止修改。原 PDF 讲义已转换为 `test/docs/` 下的 Markdown，PDF 原件已移除。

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

## AI 使用情况统计（待填写）

| 测试类型 | 用例总数 | AI 生成 | AI 生成-人工修改 | 手写 |
|---|---:|---:|---:|---:|
| 单元测试 | 106 | 81 | 20 | 5 |
| 集成测试 | — | — | — | — |
| 系统测试 | — | — | — | — |
| 验收测试 | — | — | — | — |

使用的 AI 工具：CodeBuddy（Claude Opus 6）。

AI 辅助说明：单元测试用例骨架、参数化数据、Mock/Stub 配置与覆盖率脚本由 AI 辅助生成，核心断言已由负责人逐条人工复核并更新来源标签（记录见 `test/unit_test/review_record.md`）；提示词按模块归档于 `test/unit_test/prompts/`。本机离线未安装 pytest-cov，覆盖率报告使用 Python 标准库 trace 生成。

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
