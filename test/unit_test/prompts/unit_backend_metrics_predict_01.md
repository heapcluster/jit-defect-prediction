# 提示词：生成评估指标与预测结果单元测试

## 基本信息
- 使用工具：CodeBuddy（Claude Opus 6）
- 使用日期：2026-12-01
- 关联测试文件：`tests/test_metrics.py`、`tests/test_predict.py`

## 提示词原文
请为缺陷预测系统的评估指标与预测后处理编写单元测试。

测试对象：
- `data_model/metrics.py`：`binary_predictions`、`compute_metrics`、`confusion`
- `backend/app/services/predict.py`：`preflight`、`run_predict`、`public_row`

要求：
1. 指标测试需给出明确的期望数值，使用 `pytest.approx` 比较浮点数；覆盖单类别数据下 AUC/AP 返回 None 的边界场景。
2. 预测测试必须 Mock 数据库 Session、模型加载、模型推理和文件写入，验证阈值包含等号、风险分数范围、预测标签数量汇总、推理异常转译为 AppError。
3. 禁止真实数据库/模型文件/网络访问。
4. 按考核说明在文件头和每条用例标注来源。

## 大模型输出摘要
生成了指标数值断言与预测流程 Mock 配置，包含阈值边界、混淆矩阵、单类别 AUC/AP、推理失败错误码等场景。

## 人工审核与修改记录
- 审核结果：修改后采纳（2026-12-03 逐条对照 `metrics.py`、`predict.py` 复核）
- 修改内容：
  - `test_metrics.py`：手算复核 accuracy 0.75 / precision 1.0 / recall 0.5 / f1 2/3 / AUC 1.0 / MCC 2/√12 全部成立；补"无正类预测"时 precision/recall/f1 = 0.0 的零除边界；原注释写"空数组"与用例内容（未知指标名）不符，改名并补"合法指标与未知指标混合"断言。
  - `test_predict.py`：复核风险分数 `[0.49, 0.75]`、阈值 0.5 判定 `[0, 1]`、`summary == {"total":2,"pos":1,"neg":1}` 与源码 `score >= threshold` 一致；补落盘 `threshold` 列取值断言；新增模型类型非法的预检分支用例。
- 弃用原因：无。
- 详见：`../review_record.md` 第 3.6–3.7 节、问题清单 R-05/R-06/R-07/R-11。
