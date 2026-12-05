# 提示词：生成覆盖率统计与报告脚本

## 基本信息
- 使用工具：CodeBuddy（Claude Opus 6）
- 使用日期：2026-12-01
- 关联文件：`coverage_run.py`、`coverage_report/`

## 提示词原文
本机离线，无法安装 `pytest-cov`。请用 Python 标准库实现覆盖率统计脚本，要求：

1. 在 trace 跟踪下运行 `test/unit_test/tests` 的 pytest 用例。
2. 统计范围限定为核心被测函数，按可执行行计算行覆盖率。
3. 输出 HTML 报告（含每文件覆盖率与逐行命中标记）、JSON 摘要、文本摘要和一个不依赖第三方库的 PDF 摘要报告。
4. 报告输出到 `test/unit_test/coverage_report/`。
5. 不修改被测代码。

## 大模型输出摘要
生成了 `coverage_run.py`：使用 `trace.Trace` 记录行执行，使用 `ast` 提取目标函数可执行行，输出 HTML/JSON/TXT/PDF 四种产物。

## 人工审核与修改记录
- 审核结果：采纳。脚本逻辑核过，2026-12-03 随审核后的用例重新跑了一遍。
- 核了什么：统计范围只是核心被测函数，需要数据库和网络的没算进来；可执行行数 476 行跟源码人工清点一致。脚本不用改。
- 结果：总体行覆盖率 91.81%（437/476），明细在 `coverage_report/summary.json`。
