# 单元测试说明

权重：25 分。权威要求见 `../docs/软件缺陷预测系统测试考核说明.md` §2。

这个目录就是这次单元测试的交付包：测试代码、覆盖率报告、说明和提示词都放在这里。所有测试都自己跑，不连数据库、不访问网络、也不读真实 Git 仓库和模型文件，换台机器直接执行就行。

## 范围与被测模块

| 模块 | 被测文件 | 核心函数 | 用例数 | 行覆盖率 |
|---|---|---|---:|---:|
| 数据校验与预处理 | `backend/app/services/validation.py` | `parse_time_utc`、`parse_bool`、`label_int`、`author_timestamp`、`normalize_table`、`detect_line`、`expected_columns`、`normalize_feature_rows` | 24 | 91.38% |
| 数据清洗 | `backend/app/services/clean.py` | `_stats`、`_normalize_operations`、`_dedup`、`_to_float`、`_missing`、`_quantile`、`_outlier`、`_label`、`_balance`、`_apply` | 24 | 92.65% |
| 通用工具 | `backend/app/utils.py` | `is_commit_hash`、`valid_name`、`safe_filename`、`sha256_hex`、`canonical_json`、`loads`、`dumps` | 12 | 未纳入函数统计 |
| 特征提取 | `data_model/features.py` | `_is_fix`、`_subsystem`、`_entropy`、`_History.update`、`_History.recent_count`、`_features_from_state`、`feature_vector` | 14 | 100% |
| SZZ 打标 | `data_model/szz.py` | `_removed_ranges`、`introducing_commits`、`label_commits` | 6 | 95.35% |
| 评估指标 | `data_model/metrics.py` | `binary_predictions`、`compute_metrics`、`confusion` | 5 | 100% |
| 预测逻辑 | `backend/app/services/predict.py` | `_features`、`_feature_count`、`preflight`、`run_predict`、`public_row` | 12 | 82.65% |
| 前端纯函数 | `frontend/src/utils/format.js` | `statusType`、`formatTime`、`formatPercent`、`formatNumber`、`maskHash`、`shortId`、`errorDetailText`、`humanError` | 9 | 未纳入 Python trace |

- 后端用例：97 条，全部通过。
- 前端用例：9 条，全部通过。
- 合计：106 条，0 失败。
- 核心被测函数总体行覆盖率：**91.81%**（437/476），高于考核要求的 80%。
- 覆盖率报告：`coverage_report/index.html`、`coverage_report/coverage_report.pdf`、`coverage_report/summary.json`、`coverage_report/coverage.txt`。

## 目录

| 路径 | 内容 |
|---|---|
| `tests/test_*.py` | 后端 pytest 测试代码，文件头含来源标注 |
| `tests/format.test.mjs` | 前端纯函数测试代码，文件头含来源标注 |
| `tests/helpers.py` | 测试数据构造器与 JobContext / Session Stub |
| `conftest.py` | 路径注入与 Git / GitOps Stub |
| `pytest.ini` | 本目录专用 pytest 配置 |
| `coverage_run.py` | 覆盖率统计与 HTML/JSON/TXT/PDF 报告生成脚本 |
| `coverage_report/` | 覆盖率报告产物 |
| `prompts/` | AI 提示词归档 |
| `review_record.md` | 人工审核与复核记录（逐条核对依据、问题清单、复跑结果） |
| `run_all.ps1` | 一键执行全部测试并生成覆盖率报告 |

## 用例来源统计

这批用例由 CodeBuddy（Claude Opus 6）生成骨架、参数化数据和 Mock 配置，之后由人工逐条审核：核对每条断言与被测源码实现是否一致，改掉不成立或不可靠的用例，再补齐 AI 漏掉的边界与异常分支。下表是审核后的最终口径。

| 模块 | 用例总数 | AI 生成 | AI 生成-人工修改 | 手写 |
|---|---:|---:|---:|---:|
| 数据校验与预处理 | 24 | 18 | 5 | 1 |
| 数据清洗 | 24 | 14 | 9 | 1 |
| 通用工具 | 12 | 11 | 1 | 0 |
| 特征提取 | 14 | 13 | 0 | 1 |
| SZZ 打标 | 6 | 4 | 1 | 1 |
| 评估指标 | 5 | 3 | 2 | 0 |
| 预测逻辑 | 12 | 10 | 1 | 1 |
| 前端纯函数 | 9 | 8 | 1 | 0 |
| **合计** | **106** | **81** | **20** | **5** |

- AI 生成用例（含人工修改后采纳）101 条，占 95.3%；其中原样采纳 81 条，采纳率 76.4%。
- 人工新增 5 条，都落在 AI 原先没覆盖的分支上：`_quantile` 分位插值、`recent_count` 的 90 天窗口、RAW_KAMEI 表头辅助列剥离、blame 失败跳过、模型类型非法。
- 提示词归档：`prompts/` 下 5 个 Markdown 文件，按模块拆开存，末尾的“人工审核与修改记录”已按实际审核结果填写。
- 审核与复核过程：逐条核对依据、发现的问题清单（11 项）、修改明细和复跑结果都记在 `review_record.md`。

### 审核改了什么

| 类型 | 说明 | 涉及数量 |
|---|---|---:|
| 修正不成立的用例 | `naive_datetime` 用例在 UTC 机器上会误判通过，改成跨时区稳定；`semantic_vector_column` 用例实际没触达语义线分支，改用 `f_0001` | 2 |
| 补核心断言 | "不覆盖已有标签"没被真正验证、落盘 `threshold` 取值没断言、零预测时 precision 边界缺、非法配置只查错误码不查文案 | 4 |
| 补边界用例 | `maskHash` 的 12/13 位边界、`safe_filename` 的 120 字符截断、`_quantile` 插值、`recent_count` 90 天窗口 | 4 |
| 修文档口径 | 文件头统计数与实际用例数不符、注释与用例内容不符 | 8 个文件 |

## 运行命令

仓库根目录执行：

```powershell
# 后端单元测试
python -m pytest -c test/unit_test/pytest.ini test/unit_test/tests

# 前端纯函数单元测试
node --test test/unit_test/tests/format.test.mjs

# 生成覆盖率报告（HTML + PDF + JSON + TXT）
python test/unit_test/coverage_run.py

# 一键执行全部测试并生成报告
powershell -ExecutionPolicy Bypass -File test/unit_test/run_all.ps1
```

联网环境若已安装 `pytest-cov`，也可使用标准命令生成全文件覆盖率：

```powershell
cd backend
python -m pytest -q --cov=app --cov=../data_model --cov-report=html:../test/unit_test/coverage_report/htmlcov
```

## 环境说明

本机是 Python 3.12.9 + pytest 9.1.1，数值计算依赖 numpy 2.5.3 和 scikit-learn 1.9.1。因为这台机器离线，`pytest-cov` 装不上，所以覆盖率报告是用 Python 自带的 `trace` 跑出来的；统计范围只算核心被测函数，没有把需要数据库或网络的集成型函数混进来。前端测试直接用 Node 24 自带的 `node:test`，不依赖 Vitest 配置，省得再装插件。
