# 单元测试提示词归档：评估指标与预测后处理

生成工具：CodeBuddy（Claude Opus 6）；日期：2026-12-01。
关联测试文件：`tests/backend/test_metrics.py`、`tests/backend/test_predict.py`。

## 生成目标

给评估指标和预测后处理写 pytest 用例，指标要有明确期望值，预测流程要隔离数据库、模型和文件写入。

## 提示词（原文）

> 请为缺陷预测系统的评估指标与预测后处理编写单元测试。
>
> 测试对象：
> - `data_model/metrics.py`：`binary_predictions`、`compute_metrics`、`confusion`
> - `backend/app/services/predict.py`：`preflight`、`run_predict`、`public_row`
>
> 要求：
> 1. 指标测试需给出明确的期望数值，使用 `pytest.approx` 比较浮点数；覆盖单类别数据下 AUC/AP 返回 None 的边界场景。
> 2. 预测测试必须 Mock 数据库 Session、模型加载、模型推理和文件写入，验证阈值包含等号、风险分数范围、预测标签数量汇总、推理异常转译为 AppError。
> 3. 禁止真实数据库/模型文件/网络访问。
> 4. 按考核说明在文件头和每条用例标注来源。

## 传给 AI 的材料

- `data_model/metrics.py`
- `backend/app/services/predict.py`
- `test/docs/软件缺陷预测系统测试考核说明.md` §2

## 人工审核与修改记录

2026-12-03 逐条对着源码核过，修改后采纳。

- 评估指标：六个指标的期望值都手算过，跟断言一致；补了“一个正样本都没有”时几个指标应该给 0 的场景；有条用例的注释写的是“空数组”，实际测的是“指标名不认识”，改正注释并补了断言。
- 预测：核了分数 0.49 和 0.75 在阈值 0.5 下应该判成 0 和 1，风险分数在 0 到 1 之间，汇总数量也对；补了落盘阈值取值的检查；新增模型类型填错时的预检用例。

没有弃用的用例。详细过程见 `../人工修改说明.md`。
