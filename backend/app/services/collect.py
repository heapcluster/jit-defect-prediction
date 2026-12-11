"""数据收集：平台接口、时间窗、SZZ 打标、专家 / 语义特征与公开格式产物。"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from app import config
from app.constants import (
    EXPERT_COLUMNS,
    EXPERT_FEATURES,
    EXPERT_METRICS,
    FEATURE_VERSION,
    META_COLUMNS,
    SEMANTIC_COLUMNS,
    SEMANTIC_FEATURES,
)
from app.errors import AppError
from app.services import artifacts, platform
from app.services.jobs import JobContext
from app.services.validation import author_timestamp, label_int, parse_time_utc
from app.utils import is_commit_hash, iso
from data_model import features as feature_lib
from data_model import gitops, semantic, szz

_PRECHECK_CACHE: dict[str, tuple] = {}


def parse_repo(repo_url: str) -> dict:
    try:
        return gitops.parse_repo_url(repo_url)
    except ValueError as exc:
        raise AppError(40001, str(exc)) from exc


def _parse_date(value, name: str):
    if value in (None, ""):
        return None
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise AppError(40001, f"{name} 必须为 YYYY-MM-DD")


def _time_window(since, until) -> tuple[int | None, int | None, str | None, str | None]:
    start = _parse_date(since, "since")
    end = _parse_date(until, "until")
    if start and end and start > end:
        raise AppError(40001, "since 不能晚于 until")
    start_ts = int(datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc).timestamp()) if start else None
    end_ts = int(datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc).timestamp()) if end else None
    return start_ts, end_ts, start.isoformat() if start else None, end.isoformat() if end else None


def _in_window(commit, start_ts: int | None, end_ts: int | None) -> bool:
    timestamp = int(commit.authored_datetime.timestamp())
    return (start_ts is None or timestamp >= start_ts) and (end_ts is None or timestamp < end_ts)


def _platform_error(exc: Exception) -> AppError:
    if isinstance(exc, platform.PlatformError):
        return AppError(50301, str(exc), exc.data())
    if isinstance(exc, LookupError):
        return AppError(40401, str(exc))
    return AppError(50301, "无法连接代码托管平台，请检查网络或代理后重试", {
        "reason": "network_unavailable",
        "detail": str(exc)[:200],
        "retry_after_seconds": None,
    })


def precheck_signature(params: dict) -> tuple:
    info = parse_repo(params.get("repo_url", ""))
    _, _, since, until = _time_window(params.get("since"), params.get("until"))
    return info["repo_url"], params.get("branch") or "", params.get("mode", "expert"), since or "", until or ""


def remember_precheck(user_id: str, params: dict) -> None:
    _PRECHECK_CACHE[user_id] = precheck_signature(params)


def check_precheck(user_id: str, params: dict) -> None:
    if _PRECHECK_CACHE.get(user_id) != precheck_signature(params):
        raise AppError(40901, "参数与最近一次成功预检不一致，请重新预检")


def _branch_span(commits) -> tuple[str | None, str | None]:
    if not commits:
        return None, None
    dates = [commit.authored_datetime.astimezone(timezone.utc).date() for commit in commits]
    return min(dates).isoformat(), max(dates).isoformat()


def _check_span(since_text: str | None, until_text: str | None, min_date: str | None, max_date: str | None) -> None:
    if since_text and min_date and since_text < min_date:
        raise AppError(40001, f"开始日期早于该分支最早提交日 {min_date}")
    if until_text and max_date and until_text > max_date:
        raise AppError(40001, f"结束日期晚于该分支最晚提交日 {max_date}")


def branch_list(repo_url: str) -> dict:
    info = parse_repo(repo_url)
    try:
        default, branches = platform.branches(info)
    except Exception as exc:
        raise _platform_error(exc) from exc
    return {"platform": info["platform"], "default_branch": default, "branches": branches}


def commit_range(repo_url: str, branch: str) -> dict:
    info = parse_repo(repo_url)
    if not branch:
        raise AppError(40001, "分支不能为空")
    try:
        repo = gitops.ensure_repo(info)
        commits = gitops.iter_commits(repo, branch)
    except Exception as exc:
        raise _platform_error(exc) from exc
    min_date, max_date = _branch_span(commits)
    return {
        "platform": info["platform"],
        "branch": branch,
        "min_date": min_date,
        "max_date": max_date,
        "commit_count": len(commits),
    }


def _format_issues(commits) -> list[str]:
    """预检阶段提前发现会导致后续校验失败的行格式问题。"""
    problems = []
    for commit in commits[:500]:
        meta = gitops.commit_meta(commit)
        if not is_commit_hash(str(meta["commit_hash"]).lower()):
            problems.append(f"提交哈希非法：{meta['commit_hash']}")
            continue
        try:
            author_timestamp({
                "author_date_unix_timestamp": meta["author_date_unix_timestamp"],
                "author_date": iso(meta["authored_at"]),
            })
        except AppError:
            problems.append(f"提交 {meta['commit_hash'][:10]} 的提交时间与时间戳不一致")
        if len(problems) >= 20:
            break
    return problems


def precheck(repo_url: str, branch: str, mode: str, warn_minutes: int, danger_minutes: int, since=None, until=None) -> dict:
    info = parse_repo(repo_url)
    if mode not in ("expert", "semantic"):
        raise AppError(40001, "解析方式非法")
    if not branch:
        raise AppError(40001, "分支不能为空")
    start_ts, end_ts, since_text, until_text = _time_window(since, until)
    try:
        repo = gitops.ensure_repo(info)
        commits = gitops.iter_commits(repo, branch)
        issues = platform.bug_issues(info)
    except Exception as exc:
        raise _platform_error(exc) from exc
    window_commits = [commit for commit in commits if _in_window(commit, start_ts, end_ts)]
    min_date, max_date = _branch_span(commits)
    _check_span(since_text, until_text, min_date, max_date)
    window_issue_count = 0
    for issue in issues:
        created = parse_time_utc(issue.get("created_at"))
        if created is None:
            continue
        timestamp = int(created.timestamp())
        if (start_ts is None or timestamp >= start_ts) and (end_ts is None or timestamp < end_ts):
            window_issue_count += 1
    message_by_hash = {commit.hexsha: commit.message for commit in commits}
    associated = platform.fill_fix_hashes(info, issues, list(message_by_hash), message_by_hash) if issues else 0
    fix_hashes = {item for issue in issues for item in issue["fix_hashes"]}
    format_issues = _format_issues(window_commits)
    warnings = []
    if mode == "semantic":
        try:
            semantic.check_available(config.SEMANTIC_TEXT_MODEL)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"语义编码器不可用，执行时会在特征计算阶段失败：{exc}")
    estimate = 30 + len(issues) * 0.05 + len(window_commits) * (0.3 if mode == "expert" else 1.0)
    minutes = math.ceil(estimate / 60)
    level = "red" if minutes >= danger_minutes else "yellow" if minutes >= warn_minutes else "none"
    return {
        "platform": info["platform"],
        "since": since_text,
        "until": until_text,
        "commit_count": len(window_commits),
        "issue_count": len(issues),
        "window_issue_count": window_issue_count,
        "fix_commit_count": len(fix_hashes),
        "associated_issue_count": associated,
        "format_issues": format_issues,
        "warnings": warnings,
        "estimate_seconds": int(math.ceil(estimate)),
        "warn_level": level,
    }


def _patch_text(commit) -> str:
    if not commit.parents:
        return ""
    try:
        diff = commit.parents[0].diff(commit, create_patch=True)
    except Exception:
        return ""
    parts = []
    for item in diff:
        path = item.b_path or item.a_path
        patch = item.diff.decode("utf-8", errors="replace") if isinstance(item.diff, bytes) else (item.diff or "")
        parts.append(f"--- {path}\n{patch}")
    return "\n".join(parts)


def run_collect(ctx: JobContext) -> None:
    params = ctx.params
    info = parse_repo(params.get("repo_url", ""))
    branch = params.get("branch")
    mode = params.get("mode", "expert")
    if not branch:
        raise AppError(40001, "分支不能为空")
    if mode not in ("expert", "semantic"):
        raise AppError(40001, "解析方式非法")
    start_ts, end_ts, since_text, until_text = _time_window(params.get("since"), params.get("until"))

    ctx.set_stage("克隆仓库")
    try:
        repo = gitops.ensure_repo(info)
        commits = gitops.iter_commits(repo, branch)
    except Exception as exc:
        raise _platform_error(exc) from exc
    if not commits:
        raise AppError(40901, "该分支没有可收集的提交")
    min_date, max_date = _branch_span(commits)
    _check_span(since_text, until_text, min_date, max_date)
    window_commits = [commit for commit in commits if _in_window(commit, start_ts, end_ts)]
    if not window_commits:
        raise AppError(40901, "该时间范围内没有可收集的非合并提交")
    window_commits.sort(key=lambda commit: (int(commit.authored_datetime.timestamp()), commit.hexsha))
    ctx.set_total(len(window_commits))
    ctx.update(force=True)

    ctx.set_stage("拉取 issue")
    try:
        issues = platform.bug_issues(info)
    except Exception as exc:
        raise _platform_error(exc) from exc
    if not issues:
        raise AppError(40901, "该仓库无可用的缺陷 issue 数据")

    ctx.set_stage("SZZ 回溯")
    message_by_hash = {commit.hexsha: commit.message for commit in commits}
    associated = platform.fill_fix_hashes(info, issues, list(message_by_hash), message_by_hash)
    fix_hashes: list[str] = []
    for issue in issues:
        for item in issue["fix_hashes"]:
            if item not in fix_hashes:
                fix_hashes.append(item)
    if not fix_hashes:
        raise AppError(40901, "全部缺陷 issue 均未关联到修复提交")
    labels = szz.label_commits(repo, list(message_by_hash), fix_hashes)
    ctx.advance(len(window_commits) // 3, "SZZ 回溯")

    ctx.set_stage("特征计算")
    feature_map: dict[str, list[float]] = {}
    if mode == "expert":
        computed = feature_lib.compute_features_batch(repo, commits)
        for commit in window_commits:
            values = computed[commit.hexsha]
            feature_map[commit.hexsha] = [
                float(values.get("entropy" if name == "entrophy" else name, 0.0) or 0.0)
                for name in EXPERT_FEATURES
            ]
        columns = EXPERT_COLUMNS
    else:
        texts = [semantic.compose_text(commit.message, _patch_text(commit)) for commit in window_commits]
        vectors = semantic.encode_texts(texts, config.SEMANTIC_TEXT_MODEL, config.SEMANTIC_MAX_LEN)
        for index, commit in enumerate(window_commits):
            feature_map[commit.hexsha] = [float(value) for value in vectors[index].tolist()]
        columns = SEMANTIC_COLUMNS
    ctx.advance(len(window_commits) // 3, "特征计算")

    rows = []
    patch_ids: dict[str, str] = {}
    for commit in window_commits:
        meta = gitops.commit_meta(commit)
        label = labels.get(commit.hexsha, {"is_bug_inducing": 0, "fix_commit_hash": None})
        patch_ids[meta["commit_hash"]] = gitops.patch_fingerprint(commit)
        row = {
            "commit_hash": meta["commit_hash"],
            "author_name": meta["author_name"],
            "author_date_unix_timestamp": meta["author_date_unix_timestamp"],
            "author_email": meta["author_email"],
            "author_date": iso(meta["authored_at"]),
            "commit_message": meta["message"],
            "contains_bug": bool(label["is_bug_inducing"]),
            "label_method": "szz",
            "fix_commit_hash": label["fix_commit_hash"] or "",
            "parent_hash": meta["parent_hash"] or "",
        }
        if mode == "expert":
            values = feature_map[commit.hexsha]
            row["fix"] = bool(values[0])
            for name, value in zip(EXPERT_METRICS, values[1:]):
                row[name] = value
        else:
            for name, value in zip(SEMANTIC_FEATURES, feature_map[commit.hexsha]):
                row[name] = value
        rows.append(row)
    pos = sum(1 for row in rows if label_int(row) == 1)

    out_dir = artifacts.output_dir(ctx.user_id, ctx.job_id)
    data_path = out_dir / "data.csv"
    artifacts.write_csv(data_path, columns, rows)
    manifest = {
        "job_id": ctx.job_id,
        "kind": "collect",
        "user_id": ctx.user_id,
        "created_at": iso(datetime.now()),
        "line": mode,
        "columns": columns,
        "row_count": len(rows),
        "files": [{"name": "data.csv", "size": data_path.stat().st_size, "sha256": artifacts.file_sha256(data_path)}],
        "repo": {
            "repo_url": info["repo_url"],
            "repo_name": info["repo_name"],
            "platform": info["platform"],
            "branch": branch,
            "head_hash": commits[-1].hexsha if commits else None,
        },
    }
    manifest_path = out_dir / "manifest.json"
    patch_ids_path = out_dir / "patch_ids.json"
    artifacts.write_manifest(manifest_path, manifest)
    artifacts.write_json(patch_ids_path, patch_ids)
    artifacts.write_json(
        out_dir / "steps.json",
        {"issues": len(issues), "associated_issues": associated, "fix_commits": len(fix_hashes), "sample": len(rows)},
    )
    ctx.advance(len(window_commits), "完成")
    ctx.set_output({
        "data_path": artifacts.rel(data_path),
        "manifest_path": artifacts.rel(manifest_path),
        "patch_ids_path": artifacts.rel(patch_ids_path),
        "columns": columns,
        "row_count": len(rows),
        "line": mode,
        "feature_version": FEATURE_VERSION[mode],
        "source_type": "git_repo",
        "since": since_text,
        "until": until_text,
        "summary": {"total": len(rows), "pos": pos, "neg": len(rows) - pos},
        "repo": manifest["repo"],
    })


def preview(job_output: dict) -> dict:
    columns, rows = artifacts.read_table(artifacts.resolve(job_output["data_path"]))
    core = ["commit_hash", "author_date", "author_name", "contains_bug"]
    features = [name for name in columns if name not in META_COLUMNS and name != "contains_bug"]
    return {"columns": core + features[:6], "rows": rows, "all_columns": columns}