# 单元测试人工审核与复核记录

> 对应考核说明 `../docs/软件缺陷预测系统测试考核说明.md` §1.2 `AI-R1` / `AI-R3` / `AI-R4` 与 §6.2「人工审核与修改记录」。
>
> 审核对象：`test/unit_test/` 下全部单元测试（后端 pytest 97 条 + 前端 node:test 9 条，共 106 条）。
>
> 审核范围限定：仅单元测试，不涉及集成/系统/验收测试。

## 一、审核基本信息

| 项 | 内容 |
|---|---|
| 审核对象 | `tests/test_validation.py`、`test_clean.py`、`test_utils.py`、`test_features.py`、`test_szz.py`、`test_metrics.py`、`test_predict.py`、`format.test.mjs` |
| 被测源码版本 | `backend/app/services/{validation,clean,predict}.py`、`backend/app/utils.py`、`data_model/{features,szz,metrics}.py`、`frontend/src/utils/format.js` |
| AI 生成工具 | CodeBuddy（Claude Opus 6），提示词见 `prompts/` |
| 审核方式 | 逐条对照被测源码阅读断言 → 判定断言是否真实验证了业务逻辑 → 修改不成立或不可靠的用例 → 全量复跑验证 |
| 审核日期 | 2026-12-03 |
| 审核结论 | 修改后采纳：106 条全部通过，其中 20 条经人工修改后采纳，5 条由人工新增 |

## 二、审核方法

1. **断言溯源**：每条用例的期望值都回到被测函数的实现逐行核对（例如 `_outlier` 的 IQR 边界用 `_quantile` 的线性插值公式手算：样本 1/2/3/4/100 的 Q1=2、Q3=4 → 上界 7，故 `iqr_clip` 期望 7.0、`iqr_drop` 期望保留 4 行）。
2. **等价类与边界值检查**：确认正常/边界/异常三类输入齐全，重点看边界点是否取到了"等于"与"刚好越界"两侧。
3. **断言有效性检查**：确认断言针对业务输出（错误码、错误文案、风险分数、阈值判定、标签映射），排除 `assert True` 类空断言、"只断言抛异常不看原因"的弱断言。
4. **可移植性检查**：确认用例不依赖本机时区、执行顺序、外部网络与数据库。
5. **复跑验证**：修改后执行 `run_all.ps1` 全量复跑并重新生成覆盖率报告。

## 三、逐文件审核结论

图例：**通过** = AI 生成后人工逐条核对，断言成立，原样采纳；**修改** = 人工改动了测试数据或断言；**新增** = 人工补充的缺失用例。

### 3.1 `tests/test_validation.py`（24 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_parse_time_utc_with_valid_formats`（3） | ISO/斜杠带偏移/空值三类，`Z` 替换与 `%z` 解析结果均为 UTC | 通过 |
| `test_parse_time_utc_with_invalid_format_raises` | 错误码 42201 与文案"提交时间格式非法" | 通过 |
| `test_parse_bool_equivalent_classes`（7） | 布尔、0/1、大小写字符串、越界数字 2、非法文本；同时验证 `label_int` 走同一口径 | 通过 |
| `test_author_timestamp_accepts_consistent_row` | `1704153600` 与 `2024-01-02T00:00:00+00:00` 一致 | 通过 |
| `test_author_timestamp_rejects_inconsistent_rows`（4） | 负数、时间戳+1、无时区时间、非整数四类 | **修改** |
| `test_normalize_table_accepts_valid_expert_rows` | `fix`/`contains_bug` 字符串转 bool，时间戳回填 | 通过 |
| `test_normalize_table_rejects_duplicate_commit_hash` | `duplicate_commit_hash` 明细 | 通过 |
| `test_normalize_table_rejects_invalid_rows` | 非法哈希与非法标签的行号 `[1, 2]` | 通过 |
| `test_normalize_table_allows_missing_label_column` | `allow_missing_label=True` 时命中无标签列契约 | 通过 |
| `test_normalize_feature_rows_defaults_and_fix_conversion` | `fix` 转 1.0、缺失列补 0.0 | 通过 |
| `test_normalize_feature_rows_with_non_numeric_value_raises` | 非数值抛 `ValueError` | 通过 |
| `test_detect_line_and_expected_columns` | 两条线表头识别 + 错误码 | **修改** |
| `test_normalize_table_strips_raw_kamei_aux_columns` | 公开 Kamei 表头剔除 6 个辅助列 | **新增** |

修改明细：

- **时区依赖（原用例缺陷）**：原 `naive_datetime` 用例取 `2024-01-02T00:00:00`（无时区），源码按本地时区解释，在 UTC 环境上恰好等于 `TIMESTAMP`，`author_timestamp` 不会报错，用例会失败。改为 `2024-01-01T00:00:00`（相差一天），任何时区（最大 ±14h）下都必然判定为不一致，断言与运行环境无关。
- **补 unlabeled 列契约**：原用例只断言了 semantic 无标签列，专家线无标签列 `EXPERT_UNLABELED_COLUMNS` 未被验证，补 `expected_columns("expert", labeled=False)` 与 `detect_line(..., allow_missing_bug=True)` 断言，并补充"未显式允许时必须报错"的反向断言。

### 3.2 `tests/test_clean.py`（24 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_normalize_operations_merges_defaults_and_custom_params` | 默认参数与自定义参数合并，`dedup` 默认 `key=full` | 通过 |
| `test_normalize_operations_rejects_invalid_config`（9） | 空操作、未知操作、非法 mode/method/key、非法列、columns 非数组、语义线列 | **修改** |
| `test_dedup_keeps_expected_rows`（2） | 整行去重 3 行、按哈希去重 2 行且保留首行 | 通过 |
| `test_missing_drop_removes_rows_with_blank_column` | 空串视为缺失并整行删除 | 通过 |
| `test_missing_mean_fills_numeric_column` | 均值 (1+3)/2=2.0，非缺失值不被改写 | 通过 |
| `test_missing_mode_fills_categorical_column` | 众数 "a" | 通过 |
| `test_missing_mean_rejects_non_numeric_column` | 非数值列无法均值填充 → 40001 | 通过 |
| `test_outlier_iqr_clip_and_drop`（2） | 手算 Q1=2、Q3=4、IQR=2、上界 7 → clip 得 7.0、drop 剩 4 行 | 通过 |
| `test_label_keeps_only_valid_binary_labels` | 1 与 "false" 保留，"unknown" 丢弃 | 通过 |
| `test_balance_undersamples_majority_class` | 少数类 2 → 多数类裁到 2，总数 4 | 通过 |
| `test_balance_rejects_ratio_below_one_and_keeps_single_class` | ratio<1 报错、单类别原样返回 | 通过 |
| `test_stats_counts_positive_and_negative_rows` | `None` 计入 neg | 通过 |
| `test_apply_dispatches_operations` | 已知操作分发、未知操作透传 | 通过 |
| `test_quantile_interpolates_between_neighbours` | 空列表回落 0.0、单样本、0.25/0.5/1.0 分位 | **新增** |

修改明细：

- **用例名与断言不符（原用例缺陷）**：`semantic_vector_column` 用例实际传的是 `["la"]`（专家线特征列），在 semantic 线上命中的是"目标列不可清洗"，而不是"语义线向量列不可清洗"分支。已改用真实语义线向量列名 `f_0001`，并把 id 改为 `semantic_feature_column`。
- **补错误文案断言**：原用例只断言 `code == 40001`，"报了错但报错原因不对"也会通过。改为参数化 `message_part`，逐类断言"至少选择一个清洗操作/未知清洗操作/缺失值方式非法/只支持欠采样/去重键非法/异常值方式非法/目标列不可清洗/columns 必须是数组"。
- 新增 `_quantile` 直测：该函数此前只被 `_outlier` 间接覆盖，插值公式与空列表回落没有被独立验证。

### 3.3 `tests/test_utils.py`（12 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_is_commit_hash_boundaries`（5） | 40 位小写通过，大写/39 位/非十六进制/None 拒绝 | 通过 |
| `test_valid_name_white_list`（5） | 中文、短横线通过，斜杠/空串/129 字符拒绝（长度上限 128） | 通过 |
| `test_safe_filename_sanitizes_and_falls_back` | 非法字符替换、空值回落 `export`、`...` 回落 | **修改** |
| `test_hash_json_and_loads_helpers` | SHA-256 已知值、`canonical_json` 排序与不转义、`loads` 容错、`dumps` 的 `default=str` | 通过 |

修改明细：补 `safe_filename` 的 120 字符截断边界与首尾空白剥离（源码 `cleaned[:120]`、`.strip()`），原用例未覆盖截断分支。

### 3.4 `tests/test_features.py`（14 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_is_fix_detects_keywords`（4） | 大小写、空串；`BUGS` 命中 `bug` | 通过 |
| `test_subsystem_extracts_first_segment`（3） | 正反斜杠归一、根目录回落 `(root)` | 通过 |
| `test_entropy_values`（4） | 均匀 1.0、偏斜 1.5、单类 0.0、空列表 0.0 | 通过 |
| `test_feature_vector_maps_alias_and_defaults` | `entrophy` ↔ `entropy` 别名、缺失补 0、维度 14 | 通过 |
| `test_recent_count_respects_ninety_day_window` | 90 天窗口右边界 | **新增** |
| `test_features_from_state_uses_only_prior_history` | 14 维逐项核对：`ns/nd/nf/la/ld/lt/fix/ndev/age/nuc/exp/rexp/sexp` | 通过 |

说明：`_features_from_state` 的 14 项断言全部为时间窗口与历史统计的核心输出（`age` 取 10 天差、`nuc`/`exp`/`rexp` 取历史计数）。人工核对了 `_History.update` 的入参只喂入前一个提交，确认"只用当前提交之前的历史"这一核心约束成立。

### 3.5 `tests/test_szz.py`（6 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_removed_ranges_parses_hunk_headers` | `-10,3` → (10,12)、省略 count → (20,20) | 通过 |
| `test_removed_ranges_ignores_non_removal_hunks` | count=0 的纯新增 hunk 不入区间 | 通过 |
| `test_introducing_commits_traces_blame_result` | blame 参数含 `-L5,6`，40 位哈希被收集 | 通过 |
| `test_introducing_commits_returns_empty_for_invalid_or_root_commit` | 无效提交与根提交（无父）返回空集 | 通过 |
| `test_label_commits_marks_bug_inducing_commits` | 只给样本内提交打标 | **修改** |
| `test_introducing_commits_skips_failed_blame` | blame 抛 `GitCommandError` 时跳过 | **新增** |

修改明细：

- 原用例注释写着"不覆盖已有标签"，但只给了 1 个修复提交，根本触发不到 `labels[introduced]["is_bug_inducing"] == 0` 这个判断。已改为两个修复提交回溯到同一引入提交，断言标签保留第一个修复提交的哈希，并补"样本外提交不出现在结果里"的断言。
- 新增 blame 失败分支：源码 `except GitCommandError: continue` 此前未被覆盖，属异常隔离能力的核心分支。

### 3.6 `tests/test_metrics.py`（5 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_binary_predictions_uses_inclusive_threshold` | 0.5 取等号判为正类（`>=`） | 通过 |
| `test_compute_metrics_returns_expected_values` | 手算 accuracy 0.75 / precision 1.0 / recall 0.5 / f1 2/3 / AUC 1.0 / MCC 2/√12 | **修改** |
| `test_compute_metrics_with_single_class_returns_none_for_auc_and_ap` | 单类别时 AUC/AP 为 None、accuracy 仍为 1.0 | 通过 |
| `test_confusion_counts_tn_fp_fn_tp` | 四元组顺序 tn/fp/fn/tp = (2,0,1,1) | 通过 |
| `test_compute_metrics_ignores_unknown_metric_names` | 未知指标名被跳过 | **修改** |

修改明细：

- 补"无正类预测"的零除边界：`zero_division=0` 下 precision/recall/f1 必须为 0.0 而不是抛异常或 NaN。
- 原用例注释写"空数组不应抛出异常"，实际测的是未知指标名，按真实行为改正注释并补"合法指标与未知指标混合时只返回合法指标"的断言。

### 3.7 `tests/test_predict.py`（12 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `test_features_returns_line_specific_columns` | 专家 14 列 / 语义 768 列 | 通过 |
| `test_feature_count_reads_supported_model_types` | 三种模型对象的特征数读取与 None 回落 | 通过 |
| `test_preflight_accepts_valid_saved_model` | 合法模型返回待预测行数 2 | 通过 |
| `test_preflight_rejects_inconsistent_inputs`（4） | 线不一致 40001、版本不一致 42201、阈值越界 40001、空数据 40901 | 通过 |
| `test_public_row_normalizes_types_and_missing_values` | 类型归一与空行回落（`risk_score` 0.0、`predicted_label` 0） | 通过 |
| `test_run_predict_applies_threshold_and_isolates_dependencies` | 风险分数、阈值判定、分数范围、汇总 | **修改** |
| `test_run_predict_wraps_inference_failure` | 推理异常包成 50301 且保留原因 | 通过 |
| `test_run_predict_rejects_invalid_threshold` | 阈值 1.2 时 40001 且不落盘 | 通过 |
| `test_preflight_rejects_unknown_model_kind` | 模型类型非法 40001 | **新增** |

修改明细：

- 核心断言复核：`[0.49, 0.75]` + 阈值 0.5 → `[0, 1]`，`risk_score ∈ [0,1]`，`summary == {"total":2,"pos":1,"neg":1}`，与 `run_predict` 的 `score >= threshold` 判定一致，人工确认成立。
- 补 `threshold` 列取值断言：原用例只断言了 `PREDICTION_EXTRA_COLUMNS` 存在，没有断言落盘阈值等于请求阈值。
- 新增模型类型非法分支：`preflight` 中 `else: raise AppError(40001, "模型类型非法")` 此前未被覆盖。

### 3.8 `tests/format.test.mjs`（9 条）

| 用例 | 核对要点 | 结论 |
|---|---|---|
| `formats percentages with configurable digits` | 82.34%、digits=0 的 100%、null 与非数字回落 `—` | 通过 |
| `formats numbers and removes trailing zeros` | `1.2346`、`String(Number(...))` 去尾零、undefined 回落 | 通过 |
| `masks long commit hashes only` | 40 位截断、短串原样、null 回落 | **修改** |
| `shortens prefixed ids` | 前缀剥离 + 8 位截断、无前缀原样、null 回落 | 通过 |
| `formats valid timestamps and preserves invalid ones` | 本地时间格式化、非法值原样返回、空串回落 | 通过 |
| `maps all status branches` | 三个 success、两个 danger、warning、默认 info | 通过 |
| `describes column mismatch` | 列错位文案与 `humanError` 拼接 | 通过 |
| `describes invalid rows and duplicate hashes` | 行号用"、"连接、重复提交、空详情返回空串 | 通过 |
| `falls back to the original message` | 无详情回落原始消息、空对象回落"请求失败" | 通过 |

修改明细：补 `maskHash` 的截断边界 `hash.length > head + 4`（head=8 时 12 位不截断、13 位截断），原用例只测了 40 位与 3 位两个远离边界点。

## 四、审核发现的问题清单

| 编号 | 文件 | 问题 | 严重程度 | 处理 |
|---|---|---|---|---|
| R-01 | `test_validation.py` | `naive_datetime` 用例在 UTC 机器上会误判通过，属环境依赖的 flaky 用例 | 高 | 换用相差一天的无时区时间，使断言与本地时区无关 |
| R-02 | `test_clean.py` | `semantic_vector_column` 用例名与断言不符，实际未触达语义线向量列分支 | 中 | 改用 `f_0001` 并改名，同时断言错误文案 |
| R-03 | `test_clean.py` | 9 条非法配置用例只断言错误码不查原因，弱断言 | 中 | 增加 `message_part` 参数逐类断言错误文案 |
| R-04 | `test_szz.py` | "不覆盖已有标签"注释与用例内容不符，核心逻辑未被验证 | 高 | 改为两个修复提交指向同一引入提交，断言保留首个 |
| R-05 | `test_metrics.py` | 注释写"空数组"，实际内容为未知指标名 | 低 | 改名并改正注释，补混合指标断言 |
| R-06 | `test_metrics.py` | 缺少"无正类预测"的零除边界 | 中 | 补 precision/recall/f1 均为 0.0 的断言 |
| R-07 | `test_predict.py` | 未断言落盘 `threshold` 取值 | 中 | 补 `row["threshold"] == 0.5` 断言 |
| R-08 | `test_utils.py` | `safe_filename` 未覆盖 120 字符截断 | 低 | 补截断与首尾空白边界 |
| R-09 | `format.test.mjs` | `maskHash` 未覆盖 `head+4` 截断边界 | 中 | 补 12/13 位边界断言 |
| R-10 | 全部文件 | 文件头统计数与实际用例数不符（如 `test_utils.py` 写"4 条"实际 12 条、`test_validation.py` 写"23 条"实际 23 条但分类数为 8） | 中 | 按参数化展开后的真实条数重写头部分类统计 |
| R-11 | 全部文件 | 缺少 `_quantile` 直测、`recent_count` 窗口边界、RAW_KAMEI 辅助列剥离、blame 失败、模型类型非法等分支 | 中 | 人工新增 5 条用例 |

## 五、复核（第二轮确认）

修改完成后进行第二轮复核，只做三件事：复跑、看失败、对覆盖率。

```powershell
# 后端
python -m pytest -c test/unit_test/pytest.ini test/unit_test/tests
# 前端
node --test test/unit_test/tests/format.test.mjs
# 覆盖率报告重建
python test/unit_test/coverage_run.py
```

复跑结果：

| 项 | 值 |
|---|---|
| 后端用例 | 97 条，全部通过（0 失败、0 跳过） |
| 前端用例 | 9 条，全部通过 |
| 合计 | 106 条，0 失败 |
| 后端用例耗时 | 约 4 秒（单条毫秒级，满足整包 1 分钟内要求） |
| 核心函数行覆盖率 | 91.81%（437/476），高于考核要求 80% |

各文件覆盖率（`coverage_report/summary.json`）：

| 文件 | 行覆盖率 | 相比审核前 |
|---|---:|---:|
| `backend/app/services/validation.py` | 91.38% | 89.66% → 91.38% |
| `backend/app/services/clean.py` | 92.65% | 91.91% → 92.65% |
| `backend/app/services/predict.py` | 82.65% | 80.61% → 82.65% |
| `data_model/metrics.py` | 100% | 持平 |
| `data_model/features.py` | 100% | 持平 |
| `data_model/szz.py` | 95.35% | 93.02% → 95.35% |
| 合计 | 91.81% | 90.55% → 91.81% |

复核结论：**通过**。全部断言均与源码实现一致，无环境依赖、无外部依赖、可一键复跑。

## 六、用例来源统计（审核后最终口径）

| 模块 | 用例总数 | [AI生成] | [AI生成-人工修改] | [手写] |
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

- AI 生成用例（含人工修改后采纳）= 101 条，占 95.3%；其中原样采纳 81 条（**采纳率 76.4%**，属于"有选择性采纳"区间，未盲目接收）。
- 人工新增 5 条，全部落在 AI 未覆盖的分支上（`_quantile` 插值、`recent_count` 90 天窗口、RAW_KAMEI 辅助列剥离、blame 失败、模型类型非法）。
- 每条用例前的来源标签已与上表逐条对齐，文件头注释同步更新。

## 七、签署

| 角色 | 姓名 | 日期 | 备注 |
|---|---|---|---|
| 审核（逐条核对断言、修改用例、补用例） | | 2026-12-03 | 记录见本文件第三、四节 |
| 复核（复跑验证、覆盖率核对） | | 2026-12-03 | 记录见本文件第五节 |

> 说明：按 `AI-R4`，核心断言（风险分数范围与阈值判定、SZZ 引入提交、IQR 边界、指标期望值）已逐条人工复核并在第三节点明核对依据；签署栏由本人手写签字后随交付物一同提交。
