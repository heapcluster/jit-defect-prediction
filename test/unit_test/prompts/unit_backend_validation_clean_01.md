# 提示词：生成后端数据校验与清洗单元测试

## 基本信息
- 使用工具：CodeBuddy（Claude Opus 6）
- 使用日期：2026-12-01
- 关联测试文件：`tests/test_validation.py`、`tests/test_clean.py`、`tests/test_utils.py`

## 提示词原文
你是一名软件测试工程师。请基于仓库 `test/docs/软件缺陷预测系统测试考核说明.md` §2 的要求，为以下后端纯函数编写 pytest 单元测试：

- `backend/app/services/validation.py`：`parse_time_utc`、`parse_bool`、`label_int`、`author_timestamp`、`normalize_table`、`detect_line`、`expected_columns`、`normalize_feature_rows`
- `backend/app/services/clean.py`：`_stats`、`_normalize_operations`、`_dedup`、`_to_float`、`_missing`、`_quantile`、`_outlier`、`_label`、`_balance`、`_apply`
- `backend/app/utils.py`：`is_commit_hash`、`valid_name`、`safe_filename`、`sha256_hex`、`canonical_json`、`loads`、`dumps`

约束：
1. 每个核心函数至少覆盖正常输入、边界输入、异常输入三类场景，使用等价类划分与边界值分析，不允许随机用例。
2. 禁止连接真实数据库、网络、Git 仓库或模型文件；所有外部依赖使用 Mock/Stub。
3. 断言必须针对业务逻辑核心输出，禁止 `assert True` 类无意义断言。
4. 使用 `@pytest.mark.parametrize` 减少重复，命名采用 `test_函数名_场景`。
5. 每个测试文件头部按考核说明要求标注 AI 来源比例，每条用例前标注 `[AI生成]` / `[AI生成-人工修改]` / `[手写]`。
6. 输出完整 Python 测试代码，不要修改被测代码。

## 大模型输出摘要
生成了 3 个pytest测试文件，覆盖时间解析、表头契约、提交哈希校验、数据行规范化、缺失值填充、IQR 异常值处理、标签过滤与欠采样等逻辑；提供参数化数据和 AppError 断言。

## 人工审核与修改记录
- 审核结果：修改后采纳（2026-12-03 逐条对照 `validation.py`、`clean.py`、`utils.py` 复核，106 条全部通过）
- 修改内容：
  - `test_validation.py`：`naive_datetime` 用例原取 `2024-01-02T00:00:00`，在 UTC 机器上会与 `TIMESTAMP` 相等而误判通过，改为相差一天的无时区时间；补 `expected_columns("expert", labeled=False)` 与 `detect_line(..., allow_missing_bug=True)` 断言；新增 RAW_KAMEI 表头辅助列剥离用例（原分支未覆盖）。
  - `test_clean.py`：`semantic_vector_column` 用例实际传 `["la"]`，命中"目标列不可清洗"而非语义线向量列分支，改用 `f_0001` 并改名；9 条非法配置用例补错误文案断言；新增 `_quantile` 分位插值边界用例。
  - `test_utils.py`：`safe_filename` 补 120 字符截断与首尾空白边界。
- 弃用原因：无（未整例弃用，问题用例均按上表修改后采纳）。
- 详见：`../review_record.md` 第 3.1–3.3 节、问题清单 R-01/R-02/R-03/R-08/R-10/R-11。
