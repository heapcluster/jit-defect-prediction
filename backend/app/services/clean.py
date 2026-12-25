"""数据清洗：去重、缺失值、标签规范化与异常值处理，逐步统计。"""

from __future__ import annotations

from datetime import datetime

from app.constants import (
    CLEAN_DEFAULTS,
    CLEAN_ELIGIBLE_SOURCES,
    CLEAN_OPS,
    EXPERT_FEATURES,
    FEATURE_VERSION,
    META_COLUMNS,
)
from app.errors import AppError
from app.models import Dataset, User
from app.services import artifacts, datasets, uploads
from app.services.jobs import JobContext
from app.services.validation import expected_columns, label_int, normalize_table, validate_table
from app.utils import dumps, iso, sha256_hex


IQR_FACTOR = 1.5


def _allowed_clean_columns(line: str) -> list[str]:
    if line == "expert":
        return META_COLUMNS + EXPERT_FEATURES + ["contains_bug"]
    return META_COLUMNS + ["contains_bug"]


def _stats(rows: list[dict]) -> dict:
    pos = sum(1 for row in rows if label_int(row) == 1)
    return {"pos": pos, "neg": len(rows) - pos}


def _normalize_operations(operations: list[dict]) -> list[dict]:
    if not operations:
        raise AppError(40001, "至少选择一个清洗操作")
    result = []
    for item in operations:
        op = item.get("op")
        if op not in CLEAN_OPS:
            raise AppError(40001, f"未知清洗操作：{op}")
        params = dict(CLEAN_DEFAULTS[op])
        incoming = item.get("params") or {}
        unknown = set(incoming) - set(params)
        if unknown:
            raise AppError(40001, f"未知清洗参数：{sorted(unknown)[0]}")
        params.update(incoming)
        result.append({"op": op, "params": params})
    return result


def _dedup(rows: list[dict], patch_ids: dict[str, str]) -> list[dict]:
    """按改动内容去重：同一份改动被 cherry-pick、回移到别的分支或重复提交时只留最早的一条。

    指纹缺失的行无法判定是否重复，一律保留。
    """
    seen = set()
    kept = []
    for row in rows:
        fingerprint = patch_ids.get(str(row.get("commit_hash", "")))
        if fingerprint:
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
        kept.append(row)
    return kept


def _missing(rows: list[dict], line: str) -> list[dict]:
    columns = _allowed_clean_columns(line)
    return [row for row in rows if all(str(row.get(col, "")).strip() != "" for col in columns)]


def _label(rows: list[dict]) -> list[dict]:
    return [row for row in rows if label_int(row) in (0, 1)]


def _to_float(value) -> float | None:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _quantile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        return 0.0
    pos = (len(sorted_values) - 1) * q
    low = int(pos)
    high = min(low + 1, len(sorted_values) - 1)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (pos - low)


def _outlier(rows: list[dict], line: str) -> list[dict]:
    """按 IQR 找出专家线数值特征里的极端值并整行丢弃；语义线向量列不处理。"""
    if line != "expert":
        return rows
    bounds = {}
    for column in EXPERT_FEATURES:
        values = sorted(v for v in (_to_float(row.get(column)) for row in rows) if v is not None)
        if not values:
            continue
        q1, q3 = _quantile(values, 0.25), _quantile(values, 0.75)
        iqr = q3 - q1
        if iqr <= 0:
            continue
        bounds[column] = (q1 - IQR_FACTOR * iqr, q3 + IQR_FACTOR * iqr)
    return [
        row for row in rows
        if all(
            (value := _to_float(row.get(column))) is None or low <= value <= high
            for column, (low, high) in bounds.items()
        )
    ]


def _apply(rows: list[dict], op: dict, line: str, patch_ids: dict[str, str]) -> list[dict]:
    name = op["op"]
    if name == "dedup":
        return _dedup(rows, patch_ids)
    if name == "missing":
        return _missing(rows, line)
    if name == "label":
        return _label(rows)
    return _outlier(rows, line)


def _row_fingerprints(rows: list[dict], columns: list[str]) -> dict[str, str]:
    """无 Git 指纹时按固定列序计算记录哈希，包含提交标识，避免合并不同变更。"""
    fingerprints = {}
    for row in rows:
        key = row["commit_hash"]
        digest = sha256_hex(dumps([row.get(col) for col in columns]).encode("utf-8"))
        if fingerprints.setdefault(key, digest) != digest:
            raise AppError(42201, "同一提交编号对应不同内容，请检查上传文件中的重复记录")
    return fingerprints


def load_source(user: User, source: dict, db, *, dedup: bool = False) -> dict:
    kind = source.get("kind")
    if kind == "dataset":
        dataset = datasets.owned(db, user, source.get("id", ""))
        if dataset.source_type not in CLEAN_ELIGIBLE_SOURCES:
            raise AppError(40001, "该数据集来源不可作为清洗输入")
        page = datasets.member_page(db, dataset, 1, max(dataset.sample_count, 1))
        columns = artifacts.read_json(artifacts.resolve(dataset.manifest_path))["columns"] if dataset.manifest_path else expected_columns(dataset.line)
        validate_table(columns, page["items"])
        return {
            "columns": columns,
            "rows": page["items"],
            "line": dataset.line,
            "parent_dataset_id": dataset.dataset_id,
            "feature_version": dataset.feature_version or FEATURE_VERSION.get(dataset.line),
            "repo": {
                "repo_url": dataset.repo_url,
                "repo_name": dataset.repo_name,
                "platform": dataset.platform,
                "branch": dataset.branch,
                "head_hash": dataset.head_hash,
            },
            "file_sha256": None,
            "patch_ids": page.get("patch_ids") or {},
        }
    if kind == "file":
        meta, path = uploads.read_import(user.user_id, source.get("id", ""))
        if meta.get("role") != "data":
            raise AppError(40401, "导入文件不存在")
        columns, rows = artifacts.read_table(path)
        line, columns, rows = normalize_table(columns, rows, require_unique=not dedup)
        return {
            "columns": columns,
            "rows": rows,
            "line": line,
            "parent_dataset_id": None,
            "feature_version": FEATURE_VERSION.get(line),
            "repo": {},
            "file_sha256": meta.get("sha256"),
            "patch_ids": {},
        }
    raise AppError(40001, "数据源类型非法")


def run_clean(ctx: JobContext) -> None:
    from app.db import SessionLocal

    params = ctx.params
    operations = _normalize_operations(params.get("operations") or [])
    dedup = any(item["op"] == "dedup" for item in operations)
    with SessionLocal() as session:
        user = session.get(User, ctx.user_id)
        source = load_source(user, params.get("source") or {}, session, dedup=dedup)
    if not source["patch_ids"]:
        source["patch_ids"] = _row_fingerprints(source["rows"], source["columns"])
    ctx.set_total(len(operations))
    ctx.update(force=True)
    rows = source["rows"]
    steps = []
    for item in operations:
        ctx.check()
        ctx.set_stage(f"{item['op']}")
        before = len(rows)
        rows = _apply(rows, item, source["line"], source["patch_ids"])
        after = len(rows)
        steps.append({
            "op": item["op"],
            "before": before,
            "after": after,
            "changed": before - after,
            "stats": _stats(rows),
        })
        ctx.advance(1)
    if not rows:
        raise AppError(40901, "清洗结果为空")
    line = source["line"]
    columns = source["columns"]
    out_dir = artifacts.output_dir(ctx.user_id, ctx.job_id)
    data_path = out_dir / "data.csv"
    artifacts.write_csv(data_path, columns, rows)
    manifest = {
        "job_id": ctx.job_id,
        "kind": "clean",
        "user_id": ctx.user_id,
        "created_at": iso(datetime.now()),
        "line": line,
        "columns": columns,
        "row_count": len(rows),
        "files": [{"name": "data.csv", "size": data_path.stat().st_size, "sha256": artifacts.file_sha256(data_path)}],
        "repo": source["repo"],
    }
    artifacts.write_manifest(out_dir / "manifest.json", manifest)
    artifacts.write_json(out_dir / "steps.json", {"steps": steps})
    stats = _stats(rows)
    kept_hashes = {str(row.get("commit_hash", "")) for row in rows}
    patch_ids = {h: pid for h, pid in source["patch_ids"].items() if h in kept_hashes}
    patch_ids_path = out_dir / "patch_ids.json"
    artifacts.write_json(patch_ids_path, patch_ids)
    ctx.set_output({
        "data_path": artifacts.rel(data_path),
        "manifest_path": artifacts.rel(out_dir / "manifest.json"),
        "patch_ids_path": artifacts.rel(patch_ids_path),
        "columns": columns,
        "row_count": len(rows),
        "line": line,
        "feature_version": source["feature_version"],
        "source_type": "clean" if source["parent_dataset_id"] else "upload",
        "parent_dataset_id": source["parent_dataset_id"],
        "file_sha256": source["file_sha256"],
        "ops_hash": artifacts.ops_hash(operations),
        "summary": {"total": len(rows), "pos": stats["pos"], "neg": stats["neg"]},
        "repo": source["repo"],
    })
