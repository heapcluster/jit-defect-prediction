# === AI 辅助说明 ===
# 本文件共 26 条测试用例（参数化展开后统计）
# [AI生成]：1 条（沿用原骨架，人工核对后保留）
# [AI生成-人工修改]：22 条（按当前 clean.py 的函数签名与行为重写）
# [手写]：3 条（分位数插值、语义线缺失值边界、IQR 为 0 的边界，人工补的用例）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_validation_clean_01.md
# 人工审核：2026-12-11 按当前 API 逐条核对，记录见 ../review_record.md
"""数据清洗操作的单元测试（对齐当前 clean.py 的 API）。"""
from __future__ import annotations

import copy

import pytest

from app.constants import EXPERT_FEATURES
from app.errors import AppError
from app.services import clean
from helpers import valid_expert_row


# [AI生成-人工修改] 正常输入：四种操作默认参数合并
def test_normalize_operations_merges_defaults():
    operations = [
        {"op": "dedup"},
        {"op": "missing", "params": {}},
        {"op": "label"},
        {"op": "outlier"},
    ]

    result = clean._normalize_operations(operations)

    assert result == [
        {"op": "dedup", "params": {}},
        {"op": "missing", "params": {}},
        {"op": "label", "params": {}},
        {"op": "outlier", "params": {}},
    ]


# [AI生成-人工修改] 异常输入：非法操作与参数必须被拒绝
@pytest.mark.parametrize(
    ("operations", "message_part"),
    [
        ([], "至少选择一个清洗操作"),
        ([{"op": "unknown"}], "未知清洗操作"),
        ([{"op": "missing", "params": {"mode": "mean"}}], "未知清洗参数"),
        ([{"op": "balance", "params": {"ratio": 1.0}}], "未知清洗操作"),
        ([{"op": "dedup", "params": {"key": "hash"}}], "未知清洗参数"),
        ([{"op": "outlier", "params": {"method": "zscore"}}], "未知清洗参数"),
        ([{"op": "missing", "params": {"columns": "ns"}}], "未知清洗参数"),
    ],
    ids=[
        "empty", "unknown_op", "bad_missing_mode", "op_balance_removed",
        "bad_dedup_key", "bad_outlier_method", "columns_not_dict",
    ],
)
def test_normalize_operations_rejects_invalid_config(operations, message_part):
    with pytest.raises(AppError) as exc:
        clean._normalize_operations(operations)
    assert exc.value.code == 40001
    assert message_part in exc.value.message


# [AI生成-人工修改] 正常：相同指纹只留第一条，不同指纹全留
def test_dedup_merges_duplicate_fingerprints():
    rows = [
        {"commit_hash": "a", "value": 1},
        {"commit_hash": "b", "value": 2},
        {"commit_hash": "c", "value": 3},
    ]
    patch_ids = {"a": "same", "b": "same"}

    result = clean._dedup(copy.deepcopy(rows), patch_ids)

    assert len(result) == 2
    assert result[0]["commit_hash"] == "a"
    assert result[1]["commit_hash"] == "c"


# [AI生成-人工修改] 边界：没有指纹的行一律保留
def test_dedup_keeps_rows_without_fingerprint():
    rows = [
        {"commit_hash": "a", "value": 1},
        {"commit_hash": "b", "value": 2},
    ]

    assert clean._dedup(copy.deepcopy(rows), {}) == rows


# [AI生成-人工修改] 正常：缺失值操作删除任意契约列为空的行（专家线）
def test_missing_drops_rows_with_blank_contract_column():
    valid = valid_expert_row(commit_hash="a" * 40, contains_bug=1)
    invalid = valid_expert_row(commit_hash="b" * 40, contains_bug=0)
    invalid["author_name"] = ""

    result = clean._missing([valid, invalid], "expert")

    assert [row["commit_hash"] for row in result] == ["a" * 40]


# [手写] 边界：语义线只检查元列和标签，不检查 768 维向量列
def test_missing_semantic_line_keeps_rows_without_feature_columns():
    rows = [
        {"commit_hash": "a", "author_name": "Alice", "author_date_unix_timestamp": 1,
         "author_email": "a@example.com", "author_date": "d", "commit_message": "m",
         "contains_bug": 1},
        {"commit_hash": "b", "author_name": "Bob", "author_date_unix_timestamp": 1,
         "author_email": "", "author_date": "d", "commit_message": "m",
         "contains_bug": 0},
    ]

    result = clean._missing(copy.deepcopy(rows), "semantic")

    assert [row["commit_hash"] for row in result] == ["a"]


# [AI生成-人工修改] 边界：契约列都非空时全部保留
def test_missing_keeps_all_rows_when_columns_present():
    rows = [
        {"commit_hash": "a", "author_name": "Alice", "author_date_unix_timestamp": 1,
         "author_email": "a@example.com", "author_date": "d", "commit_message": "m",
         "contains_bug": 1},
    ]

    assert clean._missing(copy.deepcopy(rows), "semantic") == rows


# [AI生成] 正常：标签过滤只保留 0/1
def test_label_keeps_only_valid_binary_labels():
    rows = [{"contains_bug": 1}, {"contains_bug": "false"}, {"contains_bug": "unknown"}]

    assert clean._label(rows) == [{"contains_bug": 1}, {"contains_bug": "false"}]


# [AI生成-人工修改] 边界：全部非法标签时返回空列表
def test_label_returns_empty_for_all_invalid():
    rows = [{"contains_bug": "maybe"}, {"contains_bug": None}]

    assert clean._label(rows) == []


# [手写] 边界输入：分位插值（四等分点、样本量为 1、空列表回落）
def test_quantile_interpolates_between_neighbours():
    assert clean._quantile([], 0.5) == 0.0
    assert clean._quantile([5.0], 0.75) == 5.0
    assert clean._quantile([1.0, 2.0, 3.0, 4.0], 0.25) == 1.75
    assert clean._quantile([1.0, 2.0, 3.0, 4.0], 0.5) == 2.5
    assert clean._quantile([1.0, 2.0, 3.0, 4.0], 1.0) == 4.0


# [AI生成-人工修改] 正常/边界：IQR 极值只丢 expert 线的异常行
def test_outlier_iqr_drops_extreme_rows():
    def make_row(name: str, value: float) -> dict:
        row = {column: 1.0 for column in EXPERT_FEATURES}
        row["commit_hash"] = name
        row["ns"] = value
        return row

    rows = [make_row(str(index), value) for index, value in enumerate([1, 2, 3, 4, 5, 100])]
    result = clean._outlier(copy.deepcopy(rows), "expert")
    assert [row["commit_hash"] for row in result] == ["0", "1", "2", "3", "4"]

    assert clean._outlier(copy.deepcopy(rows), "semantic") == rows


# [AI生成-人工修改] 边界：IQR 为 0 时不丢任何行
def test_outlier_keeps_rows_when_iqr_is_zero():
    def make_row(name: str, value: float) -> dict:
        row = {column: 1.0 for column in EXPERT_FEATURES}
        row["commit_hash"] = name
        row["ns"] = value
        return row

    rows = [make_row(str(index), 7.0) for index in range(4)]

    assert clean._outlier(rows, "expert") == rows


# [AI生成-人工修改] 边界：非数值特征列不参与 IQR 计算
def test_outlier_ignores_non_numeric_values():
    def make_row(name: str, value: float) -> dict:
        row = {column: 1.0 for column in EXPERT_FEATURES}
        row["commit_hash"] = name
        row["ns"] = value
        return row

    rows = [make_row("a", 1), make_row("b", 2), make_row("c", "abc")]
    result = clean._outlier(rows, "expert")

    assert [row["commit_hash"] for row in result] == ["a", "b", "c"]


# [AI生成-人工修改] 正常/边界/异常：操作分发到对应清洗函数
def test_apply_dispatches_operations():
    valid = valid_expert_row(commit_hash="a" * 40, contains_bug=1)
    invalid_label = valid_expert_row(commit_hash="b" * 40, contains_bug="unknown")
    rows = [valid, invalid_label]
    patch_ids = {"a" * 40: "same", "b" * 40: "same"}

    assert clean._apply(rows, {"op": "label", "params": {}}, "expert", patch_ids) == [valid]
    assert len(clean._apply([valid], {"op": "dedup"}, "expert", patch_ids)) == 1
    assert clean._apply(rows, {"op": "unknown"}, "expert", patch_ids) == rows


# [AI生成] 正常输入：正负样本统计
def test_stats_counts_positive_and_negative_rows():
    assert clean._stats([{"contains_bug": 1}, {"contains_bug": "false"}, {"contains_bug": None}]) == {
        "pos": 1, "neg": 2
    }


# [AI生成-人工修改] 边界：空行统计为零正零负
def test_stats_empty_rows():
    assert clean._stats([]) == {"pos": 0, "neg": 0}


# [AI生成-人工修改] 正常/边界/异常：数值转换
@pytest.mark.parametrize(
    ("value", "expected"),
    [("3.5", 3.5), (" 2 ", 2.0), ("abc", None), (None, None)],
    ids=["decimal", "padded", "invalid_text", "none"],
)
def test_to_float_parses_numeric_strings(value, expected):
    assert clean._to_float(value) == expected
