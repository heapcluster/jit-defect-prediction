# === AI 辅助说明 ===
# 本文件共 24 条测试用例（参数化展开后统计）
# [AI生成]：14 条（用例骨架与参数化数据由大模型生成，人工逐条复核断言后原样采纳）
# [AI生成-人工修改]：9 条（人工修正语义线用例的错误数据，并对每类非法配置补断言错误文案）
# [手写]：1 条（_quantile 分位插值边界由人工补充）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_validation_clean_01.md
# 人工审核：2026-12-03 逐条对照 clean.py 复核，记录见 ../review_record.md
"""数据清洗五项操作的单元测试。"""
from __future__ import annotations

import copy

import pytest

from app.errors import AppError
from app.services import clean


# [AI生成] 正常输入：默认参数与自定义参数合并
def test_normalize_operations_merges_defaults_and_custom_params():
    operations = [
        {"op": "dedup"},
        {"op": "missing", "params": {"mode": "mean", "columns": ["ns"]}},
    ]

    result = clean._normalize_operations(operations, "expert")

    assert result == [
        {"op": "dedup", "params": {"key": "full"}},
        {"op": "missing", "params": {"mode": "mean", "columns": ["ns"]}},
    ]


# [AI生成-人工修改] 异常输入：非法操作与非法参数必须被拒绝
# 人工修改：①原 "semantic_vector_column" 用例传的是 la（专家线列），实际命中的是
# "目标列不可清洗" 而非语义线向量列分支，按真实行为改名并改用 f_0001 语义线向量列；
# ②每类非法配置增加错误文案断言，确认拒绝原因正确，避免"报了错但报错原因不对"。
@pytest.mark.parametrize(
    ("operations", "message_part"),
    [
        ([], "至少选择一个清洗操作"),
        ([{"op": "unknown"}], "未知清洗操作"),
        ([{"op": "missing", "params": {"mode": "median"}}], "缺失值方式非法"),
        ([{"op": "balance", "params": {"method": "over"}}], "只支持欠采样"),
        ([{"op": "dedup", "params": {"key": "hash"}}], "去重键非法"),
        ([{"op": "outlier", "params": {"method": "zscore"}}], "异常值方式非法"),
        ([{"op": "missing", "params": {"columns": ["not_a_column"]}}], "目标列不可清洗"),
        ([{"op": "missing", "params": {"columns": "ns"}}], "columns 必须是数组"),
        ([{"op": "missing", "params": {"columns": ["f_0001"]}}], "目标列不可清洗"),
    ],
    ids=[
        "empty", "unknown_op", "bad_missing_mode", "bad_balance_method", "bad_dedup_key",
        "bad_outlier_method", "unknown_column", "columns_not_list", "semantic_feature_column",
    ],
)
def test_normalize_operations_rejects_invalid_config(operations, message_part):
    columns = operations[0].get("params", {}).get("columns") if operations else None
    line = "semantic" if columns == ["f_0001"] else "expert"
    with pytest.raises(AppError) as exc:
        clean._normalize_operations(operations, line)
    assert exc.value.code == 40001
    assert message_part in exc.value.message


# [AI生成] 正常/边界：按整行与按 commit_hash 去重
@pytest.mark.parametrize(
    ("key", "expected_count"),
    [("full", 3), ("commit_hash", 2)],
    ids=["full_row", "commit_hash"],
)
def test_dedup_keeps_expected_rows(key, expected_count):
    rows = [
        {"commit_hash": "a", "value": 1},
        {"commit_hash": "a", "value": 2},
        {"commit_hash": "b", "value": 1},
    ]

    result = clean._dedup(copy.deepcopy(rows), {"key": key})

    assert len(result) == expected_count
    assert result[0]["commit_hash"] == "a"


# [AI生成] 正常/边界：缺失值 drop / mean / mode
def test_missing_drop_removes_rows_with_blank_column():
    rows = [{"x": "1"}, {"x": ""}, {"x": "3"}]

    result = clean._missing(copy.deepcopy(rows), {"mode": "drop", "columns": ["x"]}, "expert")

    assert result == [{"x": "1"}, {"x": "3"}]


def test_missing_mean_fills_numeric_column():
    rows = [{"x": "1"}, {"x": ""}, {"x": "3"}]

    result = clean._missing(copy.deepcopy(rows), {"mode": "mean", "columns": ["x"]}, "expert")

    assert result[1]["x"] == 2.0
    assert result[0]["x"] == "1"


def test_missing_mode_fills_categorical_column():
    rows = [{"x": "a"}, {"x": "b"}, {"x": "a"}, {"x": ""}]

    result = clean._missing(copy.deepcopy(rows), {"mode": "mode", "columns": ["x"]}, "expert")

    assert result[3]["x"] == "a"


def test_missing_mean_rejects_non_numeric_column():
    rows = [{"x": "abc"}, {"x": ""}]

    with pytest.raises(AppError) as exc:
        clean._missing(copy.deepcopy(rows), {"mode": "mean", "columns": ["x"]}, "expert")
    assert exc.value.code == 40001


# [手写] 边界输入：分位插值（四等分点、样本量为 1、空列表回落）
def test_quantile_interpolates_between_neighbours():
    assert clean._quantile([], 0.5) == 0.0
    assert clean._quantile([5.0], 0.75) == 5.0
    assert clean._quantile([1.0, 2.0, 3.0, 4.0], 0.25) == 1.75
    assert clean._quantile([1.0, 2.0, 3.0, 4.0], 0.5) == 2.5
    assert clean._quantile([1.0, 2.0, 3.0, 4.0], 1.0) == 4.0


# [AI生成] 正常/边界：IQR 截断与丢弃异常值
@pytest.mark.parametrize(
    ("method", "expected_last"),
    [("iqr_clip", 7.0), ("iqr_drop", None)],
    ids=["clip", "drop"],
)
def test_outlier_iqr_clip_and_drop(method, expected_last):
    rows = [{"la": 1}, {"la": 2}, {"la": 3}, {"la": 4}, {"la": 100}]

    result = clean._outlier(
        copy.deepcopy(rows), {"method": method, "columns": ["la"]}, "expert"
    )

    if expected_last is None:
        assert len(result) == 4
        assert all(row["la"] <= 4 for row in result)
    else:
        assert len(result) == 5
        assert result[-1]["la"] == expected_last


# [AI生成] 正常/边界/异常：标签过滤与欠采样
def test_label_keeps_only_valid_binary_labels():
    rows = [{"contains_bug": 1}, {"contains_bug": "false"}, {"contains_bug": "unknown"}]

    assert clean._label(rows) == [{"contains_bug": 1}, {"contains_bug": "false"}]


def test_balance_undersamples_majority_class():
    rows = [
        {"contains_bug": 1, "id": 1}, {"contains_bug": 1, "id": 2},
        {"contains_bug": 0, "id": 3}, {"contains_bug": 0, "id": 4}, {"contains_bug": 0, "id": 5},
    ]

    result = clean._balance(rows, {"ratio": 1.0})

    assert len(result) == 4
    assert sum(1 for row in result if row["contains_bug"] == 1) == 2
    assert sum(1 for row in result if row["contains_bug"] == 0) == 2


def test_balance_rejects_ratio_below_one_and_keeps_single_class():
    rows = [{"contains_bug": 1}, {"contains_bug": 0}, {"contains_bug": 0}]

    with pytest.raises(AppError) as exc:
        clean._balance(rows, {"ratio": 0.5})
    assert exc.value.code == 40001
    assert clean._balance([{"contains_bug": 1}, {"contains_bug": 1}], {"ratio": 1.0}) == [
        {"contains_bug": 1}, {"contains_bug": 1}
    ]


# [AI生成] 正常输入：正负样本统计
def test_stats_counts_positive_and_negative_rows():
    assert clean._stats([{"contains_bug": 1}, {"contains_bug": "false"}, {"contains_bug": None}]) == {
        "pos": 1, "neg": 2
    }


# [AI生成] 正常/边界：操作分发到对应清洗函数
def test_apply_dispatches_operations():
    rows = [{"contains_bug": 1}, {"contains_bug": "maybe"}]

    assert clean._apply(rows, {"op": "label", "params": {}}, "expert") == [{"contains_bug": 1}]
    assert clean._apply(rows, {"op": "unknown", "params": {}}, "expert") == rows
