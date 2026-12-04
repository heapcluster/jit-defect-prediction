# 集成测试提示词归档：数据集与存储

## 生成目标

给数据集接口生成 pytest 集成测试，覆盖列表、搜索、分页、详情、保存、删除和资产筛选下载。

## 提示词（原文）

> 请阅读 `backend/app/api/datasets.py` 和 `storage.py`，为数据集列表、详情、保存、删除、资产列表和资产下载生成 pytest 用例。
>
> 要求：
> 1. 用 TestClient 发请求，断言真实业务数据（条数、列名、分页、source_type），不要只断言 200；
> 2. 覆盖正常、参数缺失、参数非法、边界值、跨用户越权；
> 3. 每个用例前标注 `[AI生成]`；
> 4. 输出一个 `test_integration_datasets.py`。

## 传给 AI 的材料

- `backend/app/api/datasets.py`、`storage.py`
- `backend/app/services/datasets.py`（成员表结构）
- `backend/app/constants.py`（数据集列契约）

## 人工审核与修改记录

审核结果：修改后采纳。12 条里 11 条原样保留，1 条改过。

改的是保存数据集的参数校验：AI 以为空任务号会返回 400，实际接口先去查任务，查不到直接返回 404。按真实返回码改正。

没有弃用的用例。详细过程见 `../review_record.md`。
