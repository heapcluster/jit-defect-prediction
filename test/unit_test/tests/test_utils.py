# === AI 辅助说明 ===
# 本文件共 12 条测试用例（参数化展开后统计）
# [AI生成]：11 条（用例骨架与参数化数据由大模型生成，人工逐条复核断言后原样采纳）
# [AI生成-人工修改]：1 条（人工补充 safe_filename 的 120 字符截断与首尾空白边界）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_validation_clean_01.md
# 人工审核：2026-12-03 逐条对照 utils.py 复核，记录见 ../review_record.md
"""通用工具函数单元测试。"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.utils import (
    canonical_json,
    dumps,
    is_commit_hash,
    loads,
    safe_filename,
    sha256_hex,
    sha256_text,
    valid_name,
)


# [AI生成] 正常/边界/异常：40 位小写十六进制提交哈希
@pytest.mark.parametrize(
    ("value", "expected"),
    [("a" * 40, True), ("A" * 40, False), ("a" * 39, False), ("g" * 40, False), (None, False)],
    ids=["valid", "uppercase", "too_short", "non_hex", "none"],
)
def test_is_commit_hash_boundaries(value, expected):
    assert is_commit_hash(value) is expected


# [AI生成] 正常/边界/异常：名称白名单校验
@pytest.mark.parametrize(
    ("value", "expected"),
    [("模型_1", True), ("a-b", True), ("a/b", False), ("", False), ("x" * 129, False)],
    ids=["chinese", "dash", "slash", "empty", "too_long"],
)
def test_valid_name_white_list(value, expected):
    assert valid_name(value) is expected


# [AI生成-人工修改] 正常/边界：文件名清洗与回落名（人工补 120 字符截断与首尾空白）
def test_safe_filename_sanitizes_and_falls_back():
    assert safe_filename("a/b:c?.txt") == "a_b_c_.txt"
    assert safe_filename("") == "export"
    assert safe_filename("...") == "export"
    assert len(safe_filename("x" * 200)) == 120
    assert safe_filename("  report.csv  ") == "report.csv"


# [AI生成] 正常/异常：哈希、规范化 JSON 与容错解析
def test_hash_json_and_loads_helpers():
    assert sha256_hex(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert sha256_text("abc") == sha256_hex(b"abc")
    assert canonical_json({"b": 1, "a": "中文"}) == '{"a":"中文","b":1}'
    assert loads('{"x":1}') == {"x": 1}
    assert loads("bad-json", "fallback") == "fallback"
    assert loads(None, "fallback") == "fallback"
    assert dumps({"t": datetime(2024, 1, 1, tzinfo=timezone.utc)}) == '{"t": "2024-01-01 00:00:00+00:00"}'
