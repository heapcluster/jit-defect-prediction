# 单元测试说明

权重：25 分。权威要求见 `../docs/软件缺陷预测系统测试考核说明.md` §2。

这个目录就是这次单元测试的交付包：测试代码、覆盖率报告、说明和提示词都放在这里。所有测试都自己跑，不连数据库、不访问网络、也不读真实 Git 仓库和模型文件，换台机器直接执行就行。

## 范围与被测模块

| 模块 | 被测文件 | 测了什么 | 用例数 | 行覆盖率 | 分支覆盖率 |
|---|---|---|---:|---:|---:|
| 数据校验与预处理 | `backend/app/services/validation.py` | 时间解析、布尔标签、时间戳一致性、表头和数据集规范化 | 24 | 91.38% | 90.38% |
| 数据清洗 | `backend/app/services/clean.py` | 去重、缺失值、异常值、标签过滤、统计 | 26 | 97.10% | 90.00% |
| 通用工具 | `backend/app/utils.py` | 提交哈希、名称、文件名、哈希计算和 JSON 读写 | 12 | 未纳入函数统计 | 未纳入函数统计 |
| 特征提取 | `data_model/features.py` | 修复关键词、路径归类、熵、14 维特征计算 | 14 | 100% | 83.33% |
| SZZ 打标 | `data_model/szz.py` | 删除行区间、引入提交回溯、样本打标 | 6 | 95.35% | 66.67% |
| 评估指标 | `data_model/metrics.py` | 阈值判定、准确率等指标、混淆矩阵 | 5 | 100% | 93.75% |
| 预测逻辑 | `backend/app/services/predict.py` | 特征列、模型校验、预检、预测流程、结果展示 | 12 | 82.65% | 70.59% |
| 前端纯函数 | `frontend/src/utils/format.js` | 状态、时间、百分比、数字、哈希缩写、错误提示 | 9 | 未纳入 Python trace | 未纳入 Python trace |

- 后端用例：99 条，全部通过。
- 前端用例：9 条，全部通过。
- 合计：108 条，0 失败。
- 核心被测函数总体行覆盖率：**91.81%**（381/415，当前基线重新生成），高于考核要求的 80%。
- 核心被测函数总体分支覆盖率：**81.76%**（139/170），统计的是 `if / for / while` 判断成立和不成立两条出口。
- 覆盖率报告：`coverage_report/index.html`、`coverage_report/coverage_report.pdf`、`coverage_report/summary.json`、`coverage_report/coverage.txt`。

## 目录

| 路径 | 内容 |
|---|---|
| `tests/test_*.py` | 后端 pytest 测试代码，文件头写了来源 |
| `tests/format.test.mjs` | 前端测试代码，文件头写了来源 |
| `tests/helpers.py` | 测试数据构造，以及假的任务上下文和数据库会话 |
| `conftest.py` | 路径设置，以及 Git 的假实现 |
| `pytest.ini` | pytest 配置 |
| `coverage_run.py` | 覆盖率统计和报告生成脚本 |
| `coverage_report/` | 覆盖率报告 |
| `prompts/` | AI 提示词归档 |
| `review_record.md` | 人工审核记录：发现的问题、核对依据、重跑结果 |
| `run_all.ps1` | 一键跑完所有测试并生成报告 |

## 用例来源统计

用例骨架和假数据由 CodeBuddy（Claude Opus 6）生成，之后我逐条对着源码看了一遍：期望值算得对不对、断言有没有测到点上、换台机器会不会跑不过。有问题的改掉了，漏掉的边界补上了。下表是审核之后的最终口径。

| 模块 | 用例总数 | AI 生成 | AI 生成-人工修改 | 手写 |
|---|---:|---:|---:|---:|
| 数据校验与预处理 | 24 | 18 | 5 | 1 |
| 数据清洗 | 26 | 1 | 22 | 3 |
| 通用工具 | 12 | 11 | 1 | 0 |
| 特征提取 | 14 | 13 | 0 | 1 |
| SZZ 打标 | 6 | 4 | 1 | 1 |
| 评估指标 | 5 | 3 | 2 | 0 |
| 预测逻辑 | 12 | 10 | 1 | 1 |
| 前端纯函数 | 9 | 8 | 1 | 0 |
| **合计** | **108** | **68** | **33** | **7** |

- AI 用例一共 101 条，其中 68 条原样采纳，采纳率 67.3%，不是照单全收。
- 自己写了 7 条，都是 AI 完全没覆盖的地方：分位数插值、90 天窗口边界、公开表头去辅助列、提交回溯失败、模型类型填错、语义线缺失值边界、IQR 为 0 的边界。
- 提示词按模块存在 `prompts/` 里，共 5 份，末尾都写了实际审核结果。
- 发现的问题（11 处）、怎么核对的、重跑结果都记在 `review_record.md`。

### 审核改了什么

- **两条用例换台机器就会挂**：时间用例在 UTC 机器上会误判通过，改成任何时区都成立的数据；打标用例注释说"不覆盖已有标签"，其实根本没走到那个判断，补成两个修复提交指向同一处。
- **三条用例看着在测、其实没测到点上**：清洗用例填错了列名、指标用例注释和用例内容对不上、预测用例只检查了有没有阈值这一列却没检查值。都改了。
- **九条非法输入只检查"报错了"**：现在每条都核对具体报的是什么错。
- **补了边界和漏掉的分支**：文件名截断、哈希缩写分界、一个正样本都没有、只看最近 90 天、分位数插值等。
- **文档口径统一**：8 个测试文件的开头统计和注释都跟实际对上了。

## 运行命令

仓库根目录执行：

```powershell
# 后端单元测试
python -m pytest -c test/unit_test/pytest.ini test/unit_test/tests

# 前端纯函数单元测试
node --test test/unit_test/tests/format.test.mjs

# 生成覆盖率报告（HTML + PDF + JSON + TXT，含行覆盖率和分支覆盖率）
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

本机是 Python 3.12.9 加 pytest 9.1.1，数值计算用 numpy 2.5.3 和 scikit-learn 1.9.1。机器离线，装不上 pytest-cov，覆盖率报告用 Python 自带的 `sys.settrace` 跑出来：行覆盖率看哪些代码行执行过，分支覆盖率看 `if / for / while` 的两条出口各自有没有走到。统计只算核心被测函数，需要数据库或网络的没混进来。前端用 Node 24 自带的测试工具，不用额外装插件。
