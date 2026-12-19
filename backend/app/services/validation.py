"""外部 CSV / Excel 逐列校验、公开 Kamei 适配与提交标识校验。"""

from __future__ import annotations

from datetime import datetime, timezone

from app.constants import (
    EXPERT_COLUMNS,
    EXPERT_FEATURES,
    EXPERT_UNLABELED_COLUMNS,
    META_COLUMNS,
    RAW_KAMEI_AUX_COLUMNS,
    RAW_KAMEI_COLUMNS,
    SEMANTIC_COLUMNS,
    SEMANTIC_FEATURES,
    SEMANTIC_UNLABELED_COLUMNS,
)
from app.errors import AppError
from app.utils import is_commit_hash, iso, sha256_hex

_TIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S %z",
    "%Y/%m/%d %H:%M:%S %z",
    "%Y-%m-%d %H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%d",
    "%a %b %d %H:%M:%S %Y %z",
    "%a %b %d %H:%M:%S %Y",
)


def parse_time_utc(value) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        text = str(value).strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            for fmt in _TIME_FORMATS:
                try:
                    parsed = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    continue
            else:
                raise AppError(42201, "提交时间格式非法", {"invalid_rows": []})
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed.astimezone(timezone.utc)


def parse_time(value) -> datetime | None:
    parsed = parse_time_utc(value)
    if parsed is None:
        return None
    return parsed.astimezone().replace(tzinfo=None)


def parse_bool(value) -> int | None:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value) if value in (0, 1) else None
    text = str(value).strip().lower()
    if text in ("true", "1", "1.0"):
        return 1
    if text in ("false", "0", "0.0"):
        return 0
    return None


def label_int(row: dict, name: str = "contains_bug") -> int | None:
    return parse_bool(row.get(name))


def author_timestamp(row: dict) -> int:
    raw = row.get("author_date_unix_timestamp")
    text = str(raw).strip()
    try:
        timestamp = int(text)
    except (TypeError, ValueError):
        try:
            number = float(text)
        except (TypeError, ValueError):
            raise AppError(42201, "author_date_unix_timestamp 必须为非负整数") from None
        if not number.is_integer():
            raise AppError(42201, "author_date_unix_timestamp 必须为非负整数")
        timestamp = int(number)
    if timestamp < 0:
        raise AppError(42201, "author_date_unix_timestamp 必须为非负整数")
    author_date = parse_time_utc(row.get("author_date"))
    if author_date is None:
        raise AppError(42201, "author_date 格式非法")
    if int(author_date.timestamp()) != timestamp:
        raise AppError(42201, "author_date 与 author_date_unix_timestamp 不一致")
    return timestamp


def _mismatch(expected: list[str], actual: list[str]) -> dict | None:
    for index in range(max(len(expected), len(actual))):
        want = expected[index] if index < len(expected) else None
        got = actual[index] if index < len(actual) else None
        if want != got:
            return {"column_index": index + 1, "expected": want, "actual": got}
    return None


def _candidates(allow_missing_label: bool) -> list[tuple[str, list[str]]]:
    items = [("expert", EXPERT_COLUMNS), ("semantic", SEMANTIC_COLUMNS)]
    if allow_missing_label:
        items.extend([("expert", EXPERT_UNLABELED_COLUMNS), ("semantic", SEMANTIC_UNLABELED_COLUMNS)])
    return items


_JIT_COLUMNS = {
    "transactionid", "commitdate", "ns", "nm", "nf", "entropy", "la", "ld", "lt",
    "fix", "ndev", "pd", "npt", "exp", "rexp", "sexp", "bug",
}


def _is_jit(columns: list[str]) -> bool:
    return len(columns) == len(_JIT_COLUMNS) and set(columns) == _JIT_COLUMNS


def _jit_rows(rows: list[dict], source_id: str) -> list[dict]:
    """以文件和变更编号生成内部键，保留原始编号和度量值。"""
    aliases = {"nd": "nm", "entrophy": "entropy", "age": "pd", "nuc": "npt"}
    result = []
    for index, row in enumerate(rows, 1):
        tx = str(row.get("transactionid", "")).strip()
        if not tx.isascii() or not tx.isdecimal():
            raise AppError(42201, "transactionid 必须为数字编号", {"invalid_rows": [index]})
        try:
            date = datetime.strptime(str(row["commitdate"]).strip(), "%Y/%m/%d %H:%M").astimezone()
        except (ValueError, OverflowError, OSError):
            raise AppError(42201, "commitdate 应为 年/月/日 时:分", {"invalid_rows": [index]}) from None
        # 缺失值清洗会检查作者元数据，显式标注来源未提供的字段。
        item = {name: row[aliases.get(name, name)] for name in EXPERT_FEATURES}
        item.update(
            commit_hash=sha256_hex(f"jit:{source_id}:{tx}".encode())[:40],
            author_name="未提供", author_email="未提供",
            author_date=date.isoformat(), author_date_unix_timestamp=int(date.timestamp()),
            commit_message=f"JIT transactionid={tx}", contains_bug=row["bug"],
        )
        result.append(item)
    return result


def normalize_table(
    columns: list[str],
    rows: list[dict],
    allow_missing_label: bool = False,
    require_unique: bool = True,
    source_id: str = "",
) -> tuple[str, list[str], list[dict]]:
    if _is_jit(columns):
        columns, rows = EXPERT_COLUMNS, _jit_rows(rows, source_id)
    if columns == RAW_KAMEI_COLUMNS:
        columns = [name for name in columns if name not in RAW_KAMEI_AUX_COLUMNS]
        rows = [{key: value for key, value in row.items() if key not in RAW_KAMEI_AUX_COLUMNS} for row in rows]

    candidates = _candidates(allow_missing_label)
    matched = next(((line, target) for line, target in candidates if columns == target), None)
    if matched is None:
        scored = [(line, target, _mismatch(target, columns)) for line, target in candidates]
        scored.sort(key=lambda item: (
            0 if item[2] is None else 1,
            abs(len(item[1]) - len(columns)),
            item[2]["column_index"] if item[2] else 999,
        ))
        line, target, mismatch = scored[0]
        raise AppError(42201, "表头与字段契约不一致", {
            "mismatch": mismatch or {
                "column_index": 1,
                "expected": target[0] if target else None,
                "actual": columns[0] if columns else None,
            }
        })
    line, normalized_columns = matched

    invalid_rows: list[int] = []
    hashes: set[str] = set()
    duplicate: str | None = None
    normalized_rows: list[dict] = []
    has_label = "contains_bug" in normalized_columns
    for index, row in enumerate(rows, start=1):
        item = dict(row)
        commit_hash = str(item.get("commit_hash", "")).strip()
        if not is_commit_hash(commit_hash):
            invalid_rows.append(index)
            continue
        if commit_hash in hashes and require_unique:
            duplicate = commit_hash
        hashes.add(commit_hash)
        item["commit_hash"] = commit_hash
        try:
            item["author_date_unix_timestamp"] = author_timestamp(item)
            item["author_date"] = iso(parse_time(item.get("author_date")))
        except AppError:
            invalid_rows.append(index)
            continue
        if "fix" in normalized_columns:
            fix = parse_bool(item.get("fix"))
            if fix is None:
                invalid_rows.append(index)
                continue
            item["fix"] = bool(fix)
        if has_label:
            label = parse_bool(item.get("contains_bug"))
            if label is None:
                invalid_rows.append(index)
                continue
            item["contains_bug"] = bool(label)
        normalized_rows.append(item)

    if invalid_rows:
        raise AppError(42201, "数据行不符合契约", {"invalid_rows": invalid_rows[:20]})
    if duplicate and require_unique:
        raise AppError(42201, "提交哈希重复，同一提交只能出现一次", {"duplicate_commit_hash": duplicate})
    return line, normalized_columns, normalized_rows


def detect_line(columns: list[str], allow_missing_bug: bool = False) -> str:
    if _is_jit(columns):
        return "expert"
    candidates = _candidates(allow_missing_bug)
    matched = next((line for line, target in candidates if columns == target), None)
    if matched is not None:
        return matched
    scored = [(line, target, _mismatch(target, columns)) for line, target in candidates]
    scored.sort(key=lambda item: (
        0 if item[2] is None else 1,
        abs(len(item[1]) - len(columns)),
        item[2]["column_index"] if item[2] else 999,
    ))
    _, target, mismatch = scored[0]
    raise AppError(42201, "表头与字段契约不一致", {
        "mismatch": mismatch or {"column_index": 1, "expected": target[0] if target else None, "actual": columns[0] if columns else None}
    })


def expected_columns(line: str, labeled: bool = True) -> list[str]:
    if line == "expert":
        return EXPERT_COLUMNS if labeled else EXPERT_UNLABELED_COLUMNS
    return SEMANTIC_COLUMNS if labeled else SEMANTIC_UNLABELED_COLUMNS


def validate_rows(rows: list[dict], line: str, require_bug: bool = True, require_unique: bool = True) -> None:
    columns = expected_columns(line, labeled=require_bug)
    normalize_table(columns, rows, allow_missing_label=not require_bug, require_unique=require_unique)


def validate_table(columns: list[str], rows: list[dict], allow_missing_bug: bool = False, require_unique: bool = True) -> str:
    line, _, _ = normalize_table(columns, rows, allow_missing_label=allow_missing_bug, require_unique=require_unique)
    return line


def normalize_feature_rows(rows: list[dict], line: str) -> list[list[float]]:
    features = EXPERT_FEATURES if line == "expert" else SEMANTIC_FEATURES
    result = []
    for row in rows:
        values = []
        for name in features:
            raw = row.get(name, 0)
            values.append(float(parse_bool(raw) or 0) if name == "fix" else float(raw or 0))
        result.append(values)
    return result


def meta_of(row: dict) -> dict:
    return {name: row.get(name, "") for name in META_COLUMNS}