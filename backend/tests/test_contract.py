from __future__ import annotations

import threading
from datetime import datetime, timezone

import pytest

from app.constants import EXPERT_COLUMNS, EXPERT_UNLABELED_COLUMNS, RAW_KAMEI_COLUMNS
from app.errors import AppError
from app.services import collect, platform, validation
from app.services.jobs import OUTPUT_REF_MAX_BYTES, JobContext


def _row(commit_hash: str = "a" * 40, label: bool = True) -> dict:
    when = datetime(2024, 1, 1, tzinfo=timezone.utc)
    return {
        "commit_hash": commit_hash,
        "author_name": "dev",
        "author_date_unix_timestamp": int(when.timestamp()),
        "author_email": "dev@example.com",
        "author_date": when.isoformat(),
        "commit_message": "change",
        "fix": True,
        "contains_bug": label,
        "ns": 1, "nd": 1, "nf": 1, "entrophy": 0.0, "la": 1, "ld": 0, "lt": 10,
        "ndev": 1, "age": 0, "nuc": 1, "exp": 1, "rexp": 1, "sexp": 1,
    }


# [AI生成] JIT 导入兼容性回归
def test_jit_import_preserves_metrics_and_identity():
    columns = "transactionid commitdate ns nm nf entropy la ld lt fix ndev pd npt exp rexp sexp bug".split()
    values = ["3", "2001/12/12 17:41", 1, 2, 3, 0.58, 0.09, 0, 480.66, 1, 14, 596, 0.67, 143, 133.5, 129, 0]
    raw = dict(zip(columns, values, strict=True))
    line, names, rows = validation.normalize_table(columns[::-1], [raw], source_id="a")
    assert line == "expert" and names == EXPERT_COLUMNS
    row = rows[0]
    assert [row[k] for k in ("nd", "entrophy", "age", "nuc", "la", "lt")] == [2, 0.58, 596, 0.67, 0.09, 480.66]
    assert row["fix"] is True and row["contains_bug"] is False
    assert row["commit_message"] == "JIT transactionid=3"
    assert validation.normalize_table(names, rows)[2] == rows
    other = validation.normalize_table(columns, [raw], source_id="b")[2][0]
    assert row["commit_hash"] != other["commit_hash"]
    with pytest.raises(AppError):
        validation.normalize_table(columns, [raw, raw])
    for key in ("transactionid", "commitdate", "bug"):
        with pytest.raises(AppError):
            validation.normalize_table(columns, [{**raw, key: "invalid"}])


def test_raw_kamei_27_normalized_to_21():
    row = _row()
    for name in RAW_KAMEI_COLUMNS:
        row.setdefault(name, "aux")
    line, columns, rows = validation.normalize_table(RAW_KAMEI_COLUMNS, [row])
    assert line == "expert"
    assert columns == EXPERT_COLUMNS
    assert len(columns) == 21
    assert "classification" not in rows[0]
    assert rows[0]["contains_bug"] is True


def test_old_header_rejected():
    old = ["project", "commit_id", "commit_time", "author_name", "author_email", "commit_message", "bug"]
    with pytest.raises(AppError) as exc:
        validation.normalize_table(old, [_row()])
    assert exc.value.code == 42201


def test_unlabeled_expert_accepted():
    row = _row()
    row.pop("contains_bug")
    line, columns, rows = validation.normalize_table(EXPERT_UNLABELED_COLUMNS, [row], allow_missing_label=True)
    assert line == "expert"
    assert "contains_bug" not in columns
    assert "contains_bug" not in rows[0]


def test_author_time_mismatch_rejected():
    row = _row()
    row["author_date_unix_timestamp"] += 1
    with pytest.raises(AppError):
        validation.normalize_table(EXPERT_COLUMNS, [row])


def test_output_ref_rejects_embedded_bulk_payload():
    ctx = JobContext("job-test", "user-test", {}, threading.Event())
    payload = {"patch_ids": {"a": "b" * (OUTPUT_REF_MAX_BYTES + 1)}}
    with pytest.raises(AppError) as exc:
        ctx.set_output(payload)
    assert exc.value.code == 41301


def test_gitee_bug_type_and_alphanumeric_issue():
    assert platform._is_gitee_bug({"issue_type": "缺陷（Bug）"})
    assert platform._is_gitee_bug({"issue_type": "bug"})
    assert not platform._is_gitee_bug({"issue_type": "需求（问题或诉求）"})
    issues = [{"number": "IKYMUH", "title": "bug", "fix_hashes": []}]
    commit_hash = "b" * 40
    associated = platform.fill_fix_hashes(
        {"platform": "gitee", "owner": "a", "repo": "b"},
        issues,
        [commit_hash],
        {commit_hash: "fix #IKYMUH"},
    )
    assert associated == 1
    assert issues[0]["fix_hashes"] == [commit_hash]


def test_precheck_cache_consistency():
    params = {"repo_url": "https://github.com/a/b", "branch": "main", "mode": "expert", "since": None, "until": None}
    collect.remember_precheck("u_test", params)
    collect.check_precheck("u_test", params)
    with pytest.raises(AppError) as exc:
        collect.check_precheck("u_test", {**params, "since": "2024-01-01"})
    assert exc.value.code == 40901


def test_time_window_bounds():
    start, end, since, until = collect._time_window("2024-01-01", "2024-01-31")
    assert since == "2024-01-01"
    assert until == "2024-01-31"
    assert start == int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp())
    assert end == int(datetime(2024, 2, 1, tzinfo=timezone.utc).timestamp())
    with pytest.raises(AppError):
        collect._time_window("2024-02-01", "2024-01-01")


def test_platform_cache_returns_copy():
    platform._CACHE.clear()
    calls = []

    def loader():
        calls.append(1)
        return {"issues": [{"number": "A1", "fix_hashes": []}]}

    first = platform._cached("cache-test", loader)
    second = platform._cached("cache-test", loader)
    assert len(calls) == 1
    first["issues"][0]["fix_hashes"].append("x")
    assert second["issues"][0]["fix_hashes"] == []
    assert platform._cached("cache-test", loader)["issues"][0]["fix_hashes"] == []
    platform._CACHE.clear()