# === AI 辅助说明 ===
# 本文件共 5 条测试用例（参数化展开后统计）
# [AI生成]：3 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：2 条（人工补了"一个正样本都没有"的场景，并改正了写错的注释）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_metrics_predict_01.md
# 人工审核：2026-12-03 逐条对着源码核过，记录见 ../review_record.md
"""预测评估指标单元测试。"""
from __future__ import annotations

import numpy as np
import pytest

from data_model.metrics import binary_predictions, compute_metrics, confusion


# [AI生成] 边界输入：阈值取等号时判为正类
def test_binary_predictions_uses_inclusive_threshold():
    scores = np.array([0.0, 0.49, 0.5, 1.0])

    result = binary_predictions(scores, 0.5)

    assert result.tolist() == [0, 0, 1, 1]


# [AI生成-人工修改] 正常输入：核心分类指标数值正确
# 人工补了"一个正样本都没有"的场景：几个指标应该给 0，不能抛异常。
def test_compute_metrics_returns_expected_values():
    y_true = [0, 1, 1, 0]
    y_score = [0.1, 0.9, 0.4, 0.2]

    result = compute_metrics(y_true, y_score, 0.5, ["accuracy", "precision", "recall", "f1", "auc", "mcc"])

    assert result["accuracy"] == pytest.approx(0.75)
    assert result["precision"] == pytest.approx(1.0)
    assert result["recall"] == pytest.approx(0.5)
    assert result["f1"] == pytest.approx(2 / 3)
    assert result["auc"] == pytest.approx(1.0)
    assert result["mcc"] == pytest.approx(2 / (12 ** 0.5))

    zero_pred = compute_metrics([0, 1, 0], [0.1, 0.2, 0.3], 0.5, ["precision", "recall", "f1"])
    assert zero_pred == {"precision": 0.0, "recall": 0.0, "f1": 0.0}


# [AI生成] 边界输入：单类别数据的 AUC/AP 返回 None
def test_compute_metrics_with_single_class_returns_none_for_auc_and_ap():
    result = compute_metrics([0, 0, 0], [0.1, 0.2, 0.3], 0.5, ["accuracy", "auc", "ap"])

    assert result == {"accuracy": 1.0, "auc": None, "ap": None}


# [AI生成] 正常输入：混淆矩阵四元组顺序为 tn/fp/fn/tp
def test_confusion_counts_tn_fp_fn_tp():
    assert confusion([0, 1, 1, 0], [0.1, 0.9, 0.4, 0.2], 0.5) == (2, 0, 1, 1)


# [AI生成-人工修改] 异常输入：未识别的指标名被跳过，合法指标仍正常返回
# 原注释写的是"空数组"，实际测的是指标名不认识，已改正并补断言。
def test_compute_metrics_ignores_unknown_metric_names():
    assert compute_metrics([0, 1], [0.2, 0.8], 0.5, ["unknown"]) == {}
    assert compute_metrics([0, 1], [0.2, 0.8], 0.5, ["accuracy", "unknown"]) == {"accuracy": 1.0}
