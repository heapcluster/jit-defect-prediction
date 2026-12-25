# 单元测试提示词归档：校验、清洗与通用工具

生成工具：CodeBuddy（Claude Opus 6）；日期：2026-12-01。
关联测试文件：`tests/backend/test_validation.py`、`tests/backend/test_clean.py`、`tests/backend/test_utils.py`。

## 生成目标

给后端三个纯函数模块写 pytest 用例，覆盖正常、边界和异常输入，不连数据库、网络或真实仓库。

## 提示词（原文）

> 你是一名软件测试工程师。请基于仓库 `test/docs/软件缺陷预测系统测试考核说明.md` §2 的要求，为以下后端纯函数编写 pytest 单元测试：
>
> - `backend/app/services/validation.py`：`parse_time_utc`、`parse_bool`、`label_int`、`author_timestamp`、`normalize_table`、`detect_line`、`expected_columns`、`normalize_feature_rows`
> - `backend/app/services/clean.py`：`_stats`、`_normalize_operations`、`_dedup`、`_to_float`、`_missing`、`_quantile`、`_outlier`、`_label`、`_balance`、`_apply`
> - `backend/app/utils.py`：`is_commit_hash`、`valid_name`、`safe_filename`、`sha256_hex`、`canonical_json`、`loads`、`dumps`
>
> 约束：
> 1. 每个核心函数至少覆盖正常输入、边界输入、异常输入三类场景，使用等价类划分与边界值分析，不允许随机用例。
> 2. 禁止连接真实数据库、网络、Git 仓库或模型文件；所有外部依赖使用 Mock/Stub。
> 3. 断言必须针对业务逻辑核心输出，禁止 `assert True` 类无意义断言。
> 4. 使用 `@pytest.mark.parametrize` 减少重复，命名采用 `test_函数名_场景`。
> 5. 每个测试文件头部按考核说明要求标注 AI 来源比例，每条用例前标注 `[AI生成]` / `[AI生成-人工修改]` / `[手写]`。
> 6. 输出完整 Python 测试代码，不要修改被测代码。

## 传给 AI 的材料

- `test/docs/软件缺陷预测系统测试考核说明.md` §2
- `backend/app/services/validation.py`、`backend/app/services/clean.py`
- `backend/app/utils.py`

## 人工审核与修改记录

2026-12-03 逐条对着源码核过，修改后采纳；这 60 条全部通过。

- 时间校验：有条用例在 UTC 机器上会误判通过，换掉了测试数据；另外补了专家线无标签表头的检查，还补了一条公开数据集表头去掉辅助列的用例。
- 数据清洗：有个用例叫“语义线向量列”，填的却是专家线的列，换成正确列名；9 条非法配置原来只查错误码，现在逐条查错误提示；补了分位数怎么插值的边界用例。
- 通用工具：文件名超过长度上限要截断这件事没测，补上了。

没有整条弃用的用例，有问题的都改完保留了。详细过程见 `../人工修改说明.md`。
