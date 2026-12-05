# === AI 辅助说明 ===
# 本文件共 18 条测试用例（参数化展开后统计）
# [AI生成]：18 条（2026-12-05 按新清洗契约重写）
# 2026-12-05 清洗契约由「五项操作」收敛为「按改动内容去重 + 缺失值丢弃」，原先针对
# 异常值、样本平衡、标签规范化、均值/众数填充的用例随功能一起删除，剩余用例按新签名重写。
# 人工审核：待补（2026-12-03 的逐条审核针对的是旧契约的 24 条用例，不覆盖本文件）
"""数据清洗两项操作的单元测试。"""
from __future__ import annotations

import copy

import pytest

from app.errors import AppError
from app.services import clean


def _row(commit_hash: str, **overrides) -> dict:
    row = {
        "commit_hash": commit_hash,
        "author_name": "dev",
        "author_date_unix_timestamp": 1700000000,
        "author_email": "dev@example.com",
        "author_date": "2023-11-14T22:13:20+00:00",
        "commit_message": "msg",
        "contains_bug": 0,
    }
    for name in ("fix", "ns", "nd", "nf", "entrophy", "la", "ld", "lt", "ndev", "age", "nuc", "exp", "rexp", "sexp"):
        row[name] = 1
    row.update(overrides)
    return row


# [AI生成] 正常输入：两项操作都不再接受参数，默认参数为空
def test_normalize_operations_keeps_empty_params():
    result = clean._normalize_operations([{"op": "dedup"}, {"op": "missing", "params": {}}])

    assert result == [{"op": "dedup", "params": {}}, {"op": "missing", "params": {}}]


# [AI生成] 异常输入：已下线的操作与已下线的参数都必须被拒绝，并指出原因
@pytest.mark.parametrize(
    ("operations", "message_part"),
    [
        ([], "至少选择一个清洗操作"),
        ([{"op": "unknown"}], "未知清洗操作"),
        ([{"op": "outlier"}], "未知清洗操作"),
        ([{"op": "label"}], "未知清洗操作"),
        ([{"op": "balance"}], "未知清洗操作"),
        ([{"op": "dedup", "params": {"key": "hash"}}], "未知清洗参数"),
        ([{"op": "missing", "params": {"mode": "mean"}}], "未知清洗参数"),
        ([{"op": "missing", "params": {"columns": ["ns"]}}], "未知清洗参数"),
    ],
    ids=[
        "empty", "unknown_op", "retired_outlier", "retired_label", "retired_balance",
        "retired_dedup_key", "retired_missing_mode", "retired_missing_columns",
    ],
)
def test_normalize_operations_rejects_invalid_config(operations, message_part):
    with pytest.raises(AppError) as exc:
        clean._normalize_operations(operations)
    assert exc.value.code == 40001
    assert message_part in exc.value.message


# [AI生成] 正常输入：同一份改动内容只留最早的一条
def test_dedup_keeps_earliest_row_per_fingerprint():
    rows = [_row("a"), _row("b"), _row("c")]

    result = clean._dedup(copy.deepcopy(rows), {"a": "fp1", "b": "fp1", "c": "fp2"})

    assert [row["commit_hash"] for row in result] == ["a", "c"]


# [AI生成] 边界输入：指纹缺失的行无法判定重复，一律保留
@pytest.mark.parametrize(
    "patch_ids",
    [{}, {"a": "fp1"}],
    ids=["no_fingerprints", "partial_fingerprints"],
)
def test_dedup_keeps_rows_without_fingerprint(patch_ids):
    rows = [_row("a"), _row("b"), _row("c")]

    result = clean._dedup(copy.deepcopy(rows), patch_ids)

    assert [row["commit_hash"] for row in result] == ["a", "b", "c"]


# [AI生成] 边界输入：空 diff 的提交指纹相同，因此归为同一组只留一条
def test_dedup_groups_identical_fingerprints_of_empty_diff():
    rows = [_row("a"), _row("b")]

    result = clean._dedup(copy.deepcopy(rows), {"a": "empty", "b": "empty"})

    assert [row["commit_hash"] for row in result] == ["a"]


# [AI生成] 正常/边界：缺失值只做丢弃，空串与纯空白都算缺失
def test_missing_drops_rows_with_blank_allowed_column():
    rows = [_row("a"), _row("b", ns=""), _row("c", author_name="   ")]

    result = clean._missing(copy.deepcopy(rows), "expert")

    assert [row["commit_hash"] for row in result] == ["a"]


# [AI生成] 边界输入：语义线不把向量列当作清洗目标
def test_missing_semantic_line_ignores_vector_columns():
    rows = [_row("a", f_0001=""), _row("b", f_0001="0.5")]

    result = clean._missing(copy.deepcopy(rows), "semantic")

    assert [row["commit_hash"] for row in result] == ["a", "b"]


# [AI生成] 正常输入：允许清洗的列按模型线区分
def test_allowed_clean_columns_follows_line():
    expert = clean._allowed_clean_columns("expert")
    semantic = clean._allowed_clean_columns("semantic")

    assert "ns" in expert and "contains_bug" in expert
    assert "ns" not in semantic and "contains_bug" in semantic


# [AI生成] 正常输入：正负样本统计
def test_stats_counts_positive_and_negative_rows():
    assert clean._stats([{"contains_bug": 1}, {"contains_bug": "false"}, {"contains_bug": None}]) == {
        "pos": 1, "neg": 2
    }


# [AI生成] 正常输入：操作分发到对应清洗函数
def test_apply_dispatches_operations():
    rows = [_row("a"), _row("b", ns="")]

    deduped = clean._apply(copy.deepcopy(rows), {"op": "dedup", "params": {}}, "expert", {"a": "fp1", "b": "fp2"})
    dropped = clean._apply(copy.deepcopy(rows), {"op": "missing", "params": {}}, "expert", {})

    assert [row["commit_hash"] for row in deduped] == ["a", "b"]
    assert [row["commit_hash"] for row in dropped] == ["a"]
