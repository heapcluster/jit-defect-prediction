# 集成测试提示词归档：评估

## 生成目标

给评估接口生成 pytest 集成测试，覆盖上传预测结果、预检、评估、图表、历史与导出。

## 提示词（原文）

> 请阅读 `backend/app/api/evaluate.py`，为预测结果上传、预检、启动评估、查指标、下载图表、导出指标、保存评估、查历史、删历史生成 pytest 用例。
>
> 要求：
> 1. 上传文件必须带 risk_score / predicted_label / threshold 三列；
> 2. 断言指标值在合理范围、图表是真实 PNG、历史记录能查到；
> 3. 覆盖表头错误、指标名为空、指标名不存在、阈值越界、跨用户隔离；
> 4. 每个用例前标注 `[AI生成]`；
> 5. 输出一个 `test_integration_evaluate.py`。

## 传给 AI 的材料

- `backend/app/api/evaluate.py`
- `backend/app/services/evaluate.py`
- `backend/app/constants.py`、`data_model/metrics.py`

## 人工审核与修改记录

审核结果：修改后采纳。13 条里 12 条原样保留，1 条改过。

改的是预检用例：AI 以为普通数据集也能预检，实际上接口只接受预测结果数据集，返回 400。按真实返回码改正。

没有弃用的用例。详细过程见 `../review_record.md`。
