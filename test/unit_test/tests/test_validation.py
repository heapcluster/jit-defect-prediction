# === AI 辅助说明 ===
# 本文件共 24 条测试用例（参数化展开后统计）
# [AI生成]：18 条（用例骨架与参数化数据由大模型生成，人工逐条复核断言后原样采纳）
# [AI生成-人工修改]：5 条（人工修正时区相关测试数据，并补充 unlabeled 列契约断言）
# [手写]：1 条（RAW_KAMEI 表头剥离分支由人工补充）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_validation_clean_01.md
# 人工审核：2026-12-03 逐条对照 validation.py 复核，记录见 ../review_record.md
"""数据契约与预处理校验单元测试。"""
from __future__ import annotations

import pytest

from app.constants import (
    EXPERT_COLUMNS,
    EXPERT_FEATURES,
    EXPERT_UNLABELED_COLUMNS,
    RAW_KAMEI_AUX_COLUMNS,
    RAW_KAMEI_COLUMNS,
    SEMANTIC_COLUMNS,
    SEMANTIC_UNLABELED_COLUMNS,
)
from app.errors import AppError
from app.services.validation import (
    author_timestamp,
    detect_line,
    expected_columns,
    label_int,
    normalize_feature_rows,
    normalize_table,
    parse_bool,
    parse_time_utc,
)

from helpers import HASH_A, HASH_B, TIMESTAMP, valid_expert_row


# [AI生成] 正常/边界/异常：多格式时间解析
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2024-01-02T03:04:05Z", "2024-01-02T03:04:05+00:00"),
        ("2024/01/02 11:04:05 +0800", "2024-01-02T03:04:05+00:00"),
        (None, None),
    ],
    ids=["iso_z", "slash_with_offset", "empty"],
)
def test_parse_time_utc_with_valid_formats(value, expected):
    parsed = parse_time_utc(value)
    assert (parsed.isoformat() if parsed else None) == expected


# [AI生成] 异常输入：无法识别的时间格式必须报契约错误
def test_parse_time_utc_with_invalid_format_raises():
    with pytest.raises(AppError) as exc:
        parse_time_utc("not-a-time")
    assert exc.value.code == 42201
    assert exc.value.message == "提交时间格式非法"


# [AI生成] 等价类：布尔值和常见字符串表示
@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, 1), (1, 1), ("TRUE", 1), ("false", 0), (0, 0), (2, None), ("maybe", None)],
    ids=["bool_true", "int_one", "upper_true", "lower_false", "int_zero", "invalid_number", "invalid_text"],
)
def test_parse_bool_equivalent_classes(value, expected):
    assert parse_bool(value) == expected
    assert label_int({"contains_bug": value}) == expected


# [AI生成] 正常/异常：时间戳与作者时间必须一致
def test_author_timestamp_accepts_consistent_row():
    assert author_timestamp(valid_expert_row()) == TIMESTAMP


# [AI生成-人工修改] 人工修正：原 naive_datetime 用例取 2024-01-02T00:00:00（无时区），
# 在 UTC 机器上会与 TIMESTAMP 相等导致用例失败。改为相差一天的无时区时间，
# 任何本地时区（最大 ±14h）下都必然与 UTC 时间戳不一致，断言的时区无关性由人工确认。
@pytest.mark.parametrize(
    "overrides",
    [
        {"author_date_unix_timestamp": -1},
        {"author_date_unix_timestamp": TIMESTAMP + 1},
        {"author_date": "2024-01-01T00:00:00"},
        {"author_date_unix_timestamp": "abc"},
    ],
    ids=["negative", "mismatch", "naive_datetime", "non_integer"],
)
def test_author_timestamp_rejects_inconsistent_rows(overrides):
    row = valid_expert_row()
    row.update(overrides)
    with pytest.raises(AppError) as exc:
        author_timestamp(row)
    assert exc.value.code == 42201


# [AI生成] 正常输入：专家线合法表头与行被规范化
def test_normalize_table_accepts_valid_expert_rows():
    columns = list(EXPERT_COLUMNS)
    rows = [valid_expert_row(HASH_A, contains_bug="true", fix="false")]

    line, normalized_columns, normalized_rows = normalize_table(columns, rows)

    assert line == "expert"
    assert normalized_columns == EXPERT_COLUMNS
    assert len(normalized_rows) == 1
    assert normalized_rows[0]["commit_hash"] == HASH_A
    assert normalized_rows[0]["contains_bug"] is True
    assert normalized_rows[0]["fix"] is False
    assert parse_time_utc(normalized_rows[0]["author_date"]) is not None


# [AI生成] 异常输入：重复哈希与非法行必须被拒绝
def test_normalize_table_rejects_duplicate_commit_hash():
    rows = [valid_expert_row(HASH_A), valid_expert_row(HASH_A)]

    with pytest.raises(AppError) as exc:
        normalize_table(list(EXPERT_COLUMNS), rows)

    assert exc.value.code == 42201
    assert exc.value.detail["duplicate_commit_hash"] == HASH_A


def test_normalize_table_rejects_invalid_rows():
    bad_hash = valid_expert_row("xyz")
    bad_label = valid_expert_row(HASH_B, contains_bug="unknown")
    bad_hash["author_date_unix_timestamp"] = TIMESTAMP

    with pytest.raises(AppError) as exc:
        normalize_table(list(EXPERT_COLUMNS), [bad_hash, bad_label])

    assert exc.value.code == 42201
    assert exc.value.detail["invalid_rows"] == [1, 2]


# [AI生成] 边界输入：允许缺少标签列时识别为无标签专家线
def test_normalize_table_allows_missing_label_column():
    columns = list(EXPERT_UNLABELED_COLUMNS)
    row = valid_expert_row()
    del row["contains_bug"]

    line, normalized_columns, normalized_rows = normalize_table(
        columns, [row], allow_missing_label=True
    )

    assert line == "expert"
    assert "contains_bug" not in normalized_columns
    assert len(normalized_rows) == 1


# [AI生成] 正常/边界/异常：特征行默认值与 fix 转换
def test_normalize_feature_rows_defaults_and_fix_conversion():
    rows = [{"fix": "true", "ns": "2.5"}]

    matrix = normalize_feature_rows(rows, "expert")

    assert len(matrix) == 1
    assert len(matrix[0]) == len(EXPERT_FEATURES)
    assert matrix[0][0] == 1.0
    assert matrix[0][1] == 2.5
    assert matrix[0][2] == 0.0


def test_normalize_feature_rows_with_non_numeric_value_raises():
    with pytest.raises(ValueError):
        normalize_feature_rows([{"ns": "not-a-number"}], "expert")


# [AI生成-人工修改] 正常/异常：表头识别与预期列映射（人工补 expert 无标签列断言）
def test_detect_line_and_expected_columns():
    assert detect_line(list(EXPERT_COLUMNS)) == "expert"
    assert detect_line(list(SEMANTIC_COLUMNS)) == "semantic"
    assert detect_line(list(EXPERT_UNLABELED_COLUMNS), allow_missing_bug=True) == "expert"
    assert expected_columns("expert") == EXPERT_COLUMNS
    assert expected_columns("expert", labeled=False) == EXPERT_UNLABELED_COLUMNS
    assert expected_columns("semantic", labeled=False) == SEMANTIC_UNLABELED_COLUMNS

    with pytest.raises(AppError) as exc:
        detect_line(["commit_hash", "unknown"])
    assert exc.value.code == 42201
    # 缺少标签列时必须显式允许，否则按契约差异报错
    with pytest.raises(AppError):
        detect_line(list(EXPERT_UNLABELED_COLUMNS))


# [手写] 边界输入：公开 Kamei 表头先剔除辅助列再做契约匹配
def test_normalize_table_strips_raw_kamei_aux_columns():
    row = valid_expert_row(HASH_A)
    for name in RAW_KAMEI_AUX_COLUMNS:
        row[name] = "aux"

    line, columns, rows = normalize_table(list(RAW_KAMEI_COLUMNS), [row])

    assert line == "expert"
    assert columns == EXPERT_COLUMNS
    assert not (set(columns) & set(RAW_KAMEI_AUX_COLUMNS))
    assert not (set(rows[0]) & set(RAW_KAMEI_AUX_COLUMNS))
    assert rows[0]["commit_hash"] == HASH_A
