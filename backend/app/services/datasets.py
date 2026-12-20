"""数据集保存、覆盖、成员读取与删除。"""

from __future__ import annotations

import shutil
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import config
from app.constants import EXPERT_FEATURES, PREDICTION_EXTRA_COLUMNS, PREDICTION_VIEW_COLUMNS, SEMANTIC_FEATURES
from app.errors import AppError
from app.models import Commit, Dataset, DatasetCommit, Job, Prediction, User
from app.services import artifacts, uploads
from app.services.validation import expected_columns, label_int, parse_bool, parse_time, validate_table
from app.utils import is_commit_hash, iso, loads, new_id, now, valid_name

LINE_FEATURES = {"expert": EXPERT_FEATURES, "semantic": SEMANTIC_FEATURES}


def ensure_commit(db: Session, repo_name: str, row: dict, commit_hash: str) -> str:
    """按 (repo_name, commit_hash) 幂等补齐全局提交表。"""
    repo_name = (repo_name or "").strip()
    if not repo_name:
        raise AppError(40901, "结果缺少数据集级 repo_name")
    existing = db.scalar(
        select(Commit).where(Commit.repo_name == repo_name, Commit.commit_hash == commit_hash)
    )
    if existing is not None:
        return existing.commit_id
    authored_at = parse_time(row.get("author_date"))
    if authored_at is None:
        raise AppError(42201, "新写入缺少 author_date")
    committed_at = parse_time(row.get("committed_at")) or authored_at
    commit = Commit(
        commit_id=new_id("commit"),
        commit_hash=commit_hash,
        repo_name=repo_name,
        author_name=str(row.get("author_name") or ""),
        author_email=str(row.get("author_email") or "") or None,
        committed_at=committed_at,
        authored_at=authored_at,
        message=str(row.get("commit_message") or ""),
        parent_hash=str(row.get("parent_hash") or "") or None,
    )
    db.add(commit)
    db.flush()
    return commit.commit_id


def owned(db: Session, user: User, dataset_id: str) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None or dataset.owner_user_id != user.user_id:
        raise AppError(40401, "数据集不存在")
    return dataset


def _feature_list(row: dict, line: str) -> list[float]:
    values = []
    for name in LINE_FEATURES[line]:
        raw = row.get(name, 0)
        if name == "fix":
            values.append(float(parse_bool(raw) or 0))
        else:
            values.append(float(raw or 0))
    return values


def _stats(rows: list[dict], line: str, store_features: bool = True):
    pos = sum(1 for row in rows if label_int(row) == 1)
    times = [parse_time(row.get("author_date")) for row in rows]
    times = [item for item in times if item is not None]
    return pos, len(rows) - pos if store_features else 0, (min(times) if times else None), (max(times) if times else None)


def _load_job_output(db: Session, user: User, job_id: str, kinds: tuple[str, ...]) -> tuple[Job, dict]:
    job = db.get(Job, job_id)
    if job is None or job.owner_user_id != user.user_id:
        raise AppError(40401, "任务不存在")
    if job.kind not in kinds:
        raise AppError(40001, "任务类型不支持保存为数据集")
    if job.status != "success":
        raise AppError(40001, "任务尚未成功结束")
    ref = loads(job.output_ref_json, {}) or {}
    return job, ref


def _repo_info(ref: dict) -> dict:
    return ref.get("repo") or {}


def _output_json(ref: dict, path_key: str, inline_key: str) -> dict:
    """读取任务产物中的 JSON；优先沿用旧任务内联的值，否则按引用路径读取。"""
    inline = ref.get(inline_key)
    if isinstance(inline, dict) and inline:
        return inline
    path = ref.get(path_key)
    if not path:
        return {}
    try:
        value = artifacts.read_json(artifacts.resolve(path))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _inherited(dataset: Dataset, repo: dict) -> None:
    dataset.repo_url = repo.get("repo_url")
    dataset.repo_name = repo.get("repo_name")
    dataset.platform = repo.get("platform")
    dataset.branch = repo.get("branch")
    dataset.head_hash = repo.get("head_hash")


def _write_dataset_asset(dataset_id: str, data_path: str, manifest: dict) -> str:
    target = artifacts.dataset_dir(dataset_id)
    source = artifacts.resolve(data_path)
    shutil.copy2(source, target / "data.csv")
    artifacts.write_json(target / "manifest.json", manifest)
    return artifacts.rel(target / "manifest.json")


def _insert_members(db: Session, dataset: Dataset, rows: list[dict], line: str, patch_ids: dict[str, str] | None = None) -> None:
    repo_name = dataset.repo_name
    if not repo_name:
        raise AppError(40901, "结果缺少数据集级 repo_name")
    patch_ids = patch_ids or {}
    seen: set[str] = set()
    for index, row in enumerate(rows):
        commit_hash = str(row.get("commit_hash", "")).strip().lower()
        if not is_commit_hash(commit_hash):
            raise AppError(42201, "提交哈希非法", {"invalid_rows": [index + 1]})
        if commit_hash in seen:
            raise AppError(40901, "结果存在重复 commit_hash，同一提交只能出现一次")
        seen.add(commit_hash)
        commit_id = ensure_commit(db, repo_name, row, commit_hash)
        authored_at = parse_time(row.get("author_date"))
        db.add(
            DatasetCommit(
                dataset_id=dataset.dataset_id,
                commit_id=commit_id,
                commit_hash=commit_hash,
                repo_url=dataset.repo_url,
                branch=dataset.branch,
                author_name=str(row.get("author_name") or "") or None,
                author_email=str(row.get("author_email") or "") or None,
                committed_at=parse_time(row.get("committed_at")) or authored_at,
                authored_at=authored_at,
                message=str(row.get("commit_message") or "") or None,
                parent_hash=str(row.get("parent_hash") or "") or None,
                is_bug_inducing=label_int(row),
                label_method=row.get("label_method") or ("szz" if dataset.source_type == "git_repo" else None),
                fix_commit_hash=row.get("fix_commit_hash") or None,
                patch_id=patch_ids.get(commit_hash),
                feature_json=_feature_list(row, line),
                row_no=index,
            )
        )


def save_from_job(db: Session, user: User, job_id: str, name: str) -> Dataset:
    if not valid_name(name):
        raise AppError(40001, "数据集名称非法")
    job, ref = _load_job_output(db, user, job_id, ("collect", "clean"))
    columns, rows = artifacts.read_output_table(ref.get("data_path"))
    if not rows:
        raise AppError(40901, "结果为空，无法保存")
    line = ref.get("line") or "expert"
    validate_table(columns, rows, require_unique=False)
    hashes = [str(row.get("commit_hash", "")).lower() for row in rows]
    if len(set(hashes)) != len(hashes):
        raise AppError(40901, "结果存在重复 commit_hash，请先按提交哈希去重")
    pos = sum(1 for row in rows if label_int(row) == 1)
    if pos == 0:
        raise AppError(40901, "结果正样本为 0，不可保存为可训练数据集")

    source_type = ref.get("source_type") or ("git_repo" if job.kind == "collect" else "upload")
    repo = _repo_info(ref)
    if not repo.get("repo_name") and source_type == "upload" and ref.get("file_sha256"):
        repo = {**repo, "repo_name": f"external/{ref['file_sha256']}"}
    parent_id = ref.get("parent_dataset_id")
    if source_type in ("clean", "split", "prediction") and parent_id:
        parent = db.get(Dataset, parent_id)
        if parent is None or parent.owner_user_id != user.user_id:
            raise AppError(40401, "来源数据集不存在")
    job_params = loads(job.params_json, {}) or {}
    key = None
    if source_type == "git_repo":
        since = job_params.get("since") or ref.get("since") or ""
        until = job_params.get("until") or ref.get("until") or ""
        key = artifacts.dedupe_key(
            f"collect|{(repo.get('repo_name') or '').lower()}|{repo.get('branch') or ''}|{line}|{since}|{until}"
        )
    elif source_type == "clean":
        key = artifacts.dedupe_key(f"clean|{parent_id}|{ref.get('ops_hash')}")
    elif source_type == "upload":
        key = artifacts.dedupe_key(f"upload|{ref.get('file_sha256')}|{ref.get('ops_hash')}")

    existing = None
    if key:
        existing = db.scalar(
            select(Dataset).where(Dataset.owner_user_id == user.user_id, Dataset.dedupe_key == key)
        )
    dataset = existing or Dataset(dataset_id=new_id("dataset"), owner_user_id=user.user_id, created_at=now())
    dataset.name = name
    dataset.line = line
    dataset.source_type = source_type
    dataset.parent_dataset_id = parent_id
    dataset.feature_version = ref.get("feature_version")
    dataset.sample_count = len(rows)
    dataset.pos_count = pos
    dataset.neg_count = len(rows) - pos
    dataset.time_start = min(filter(None, (parse_time(r.get("author_date")) for r in rows)), default=None)
    dataset.time_end = max(filter(None, (parse_time(r.get("author_date")) for r in rows)), default=None)
    dataset.status = "ready"
    dataset.job_id = job_id
    dataset.dedupe_key = key
    _inherited(dataset, repo)

    try:
        if existing is not None:
            db.execute(delete(DatasetCommit).where(DatasetCommit.dataset_id == dataset.dataset_id))
        else:
            db.add(dataset)
        db.flush()
        manifest = _output_json(ref, "manifest_path", "manifest") or {"columns": expected_columns(line), "row_count": len(rows)}
        dataset.manifest_path = _write_dataset_asset(dataset.dataset_id, ref["data_path"], manifest)
        _insert_members(db, dataset, rows, line, _output_json(ref, "patch_ids_path", "patch_ids"))
        db.commit()
    except FileNotFoundError as exc:
        db.rollback()
        raise AppError(40901, "结果已失效") from exc
    except Exception:
        db.rollback()
        raise
    db.refresh(dataset)
    return dataset


def save_prediction(db: Session, user: User, job_id: str, name: str) -> Dataset:
    if not valid_name(name):
        raise AppError(40001, "预测数据集名称非法")
    job, ref = _load_job_output(db, user, job_id, ("predict",))
    rows = artifacts.read_table(artifacts.resolve(ref["rows_path"]))[1]
    if not rows:
        raise AppError(40901, "预测结果为空，无法保存")
    line = ref.get("line") or "expert"
    dataset = Dataset(
        dataset_id=new_id("dataset"),
        owner_user_id=user.user_id,
        name=name,
        line=line,
        source_type="prediction",
        parent_dataset_id=ref.get("parent_dataset_id"),
        sample_count=len(rows),
        pos_count=sum(1 for row in rows if str(row.get("predicted_label")) == "1"),
        neg_count=sum(1 for row in rows if str(row.get("predicted_label")) == "0"),
        feature_version=ref.get("feature_version"),
        dedupe_key=None,
        status="ready",
        job_id=job_id,
        created_at=now(),
    )
    dataset.time_start = min(filter(None, (parse_time(r.get("author_date")) for r in rows)), default=None)
    dataset.time_end = max(filter(None, (parse_time(r.get("author_date")) for r in rows)), default=None)
    _inherited(dataset, _repo_info(ref))
    if not dataset.repo_name and ref.get("file_sha256"):
        dataset.repo_name = f"external/{ref['file_sha256']}"
    try:
        db.add(dataset)
        db.flush()
        dataset.manifest_path = _write_dataset_asset(dataset.dataset_id, ref["rows_path"], {
            "columns": ref.get("columns") or [], "row_count": len(rows), "algorithm": ref.get("algorithm"),
        })
        repo_name = dataset.repo_name
        if not repo_name:
            raise AppError(40901, "预测结果缺少数据集级 repo_name")
        for row in rows:
            commit_hash = str(row.get("commit_hash", "")).lower()
            commit_id = ensure_commit(db, repo_name, row, commit_hash)
            db.add(
                Prediction(
                    dataset_id=dataset.dataset_id,
                    commit_hash=commit_hash,
                    commit_id=commit_id,
                    model_name=ref.get("model_name"),
                    model_label=ref.get("model_label"),
                    risk_score=float(row.get("risk_score", 0) or 0),
                    predicted_label=int(float(row.get("predicted_label", 0) or 0)),
                    threshold=float(row.get("threshold", ref.get("threshold", 0.5)) or 0.5),
                    actual_label=label_int(row),
                    feature_version=ref.get("feature_version"),
                    feature_json=_feature_list(row, line),
                    predicted_at=now(),
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(dataset)
    return dataset


def save_split(db: Session, user: User, job: Job, ref: dict, name: str, parent_id: str | None) -> Dataset:
    if not valid_name(name):
        raise AppError(40001, "测试集名称非法")
    test = ref.get("test_set") or {}
    if not test.get("path"):
        raise AppError(40901, "测试集不存在")
    _, rows = artifacts.read_output_table(test["path"])
    line = ref.get("line") or "expert"
    parent = owned(db, user, parent_id) if parent_id else None
    repo = _repo_info(ref)
    if parent is None and not repo.get("repo_name"):
        # 旧训练任务未把文件校验值写入产物，仍可从原上传记录恢复来源。
        source = (loads(job.params_json, {}) or {}).get("source") or {}
        if source.get("kind") == "file" and source.get("id"):
            meta, _ = uploads.read_import(user.user_id, source["id"])
            if meta.get("page") == "train" and meta.get("role") == "data" and meta.get("sha256"):
                repo = {"repo_name": f"external/{meta['sha256']}"}
    if parent:
        repo = {field: getattr(parent, field) for field in ("repo_url", "repo_name", "platform", "branch", "head_hash")}
    if not repo.get("repo_name"):
        raise AppError(40901, "结果缺少数据集级 repo_name")
    dataset = Dataset(
        dataset_id=new_id("dataset"), owner_user_id=user.user_id, name=name, line=line,
        source_type="split", parent_dataset_id=parent_id, feature_version=ref.get("feature_version"),
        sample_count=len(rows), status="ready", job_id=job.job_id, created_at=now(),
    )
    _inherited(dataset, repo)
    pos = sum(1 for row in rows if label_int(row) == 1)
    dataset.pos_count = pos
    dataset.neg_count = len(rows) - pos
    dataset.time_start = min(filter(None, (parse_time(r.get("author_date")) for r in rows)), default=None)
    dataset.time_end = max(filter(None, (parse_time(r.get("author_date")) for r in rows)), default=None)
    try:
        db.add(dataset)
        db.flush()
        dataset.manifest_path = _write_dataset_asset(dataset.dataset_id, test["path"], {"columns": test.get("columns") or expected_columns(line), "row_count": len(rows)})
        _insert_members(db, dataset, rows, line)
    except FileNotFoundError as exc:
        raise AppError(40901, "结果已失效") from exc
    return dataset


def delete_dataset(db: Session, dataset: Dataset) -> None:
    dataset_id = dataset.dataset_id
    try:
        db.execute(delete(Prediction).where(Prediction.dataset_id == dataset_id))
        db.execute(delete(DatasetCommit).where(DatasetCommit.dataset_id == dataset_id))
        db.delete(dataset)
        db.commit()
    except Exception:
        db.rollback()
        raise
    shutil.rmtree(config.DATASETS_DIR / dataset_id, ignore_errors=True)


def member_page(db: Session, dataset: Dataset, page: int, page_size: int) -> dict:
    if dataset.source_type == "prediction":
        rows = db.scalars(select(Prediction).where(Prediction.dataset_id == dataset.dataset_id).order_by(Prediction.commit_hash)).all()
        items = []
        commit_rows = {}
        if rows:
            ids = [p.commit_id for p in rows if p.commit_id]
            if ids:
                for commit in db.scalars(select(Commit).where(Commit.commit_id.in_(ids))).all():
                    commit_rows[commit.commit_id] = commit
        for item in rows[page_size * (page - 1) : page_size * page]:
            commit = commit_rows.get(item.commit_id)
            items.append({
                "commit_hash": item.commit_hash,
                "commit_message": commit.message if commit else "",
                "author_name": commit.author_name if commit else "",
                "author_date": iso(commit.authored_at) if commit else None,
                "contains_bug": bool(item.actual_label) if item.actual_label is not None else None,
                "risk_score": float(item.risk_score),
                "predicted_label": item.predicted_label,
            })
        return {"items": items, "total": len(rows), "page": page, "page_size": page_size}

    total = db.scalar(
        select(func.count()).select_from(DatasetCommit).where(DatasetCommit.dataset_id == dataset.dataset_id)
    ) or 0
    members = db.scalars(
        select(DatasetCommit).where(DatasetCommit.dataset_id == dataset.dataset_id)
        .order_by(DatasetCommit.row_no).offset(page_size * (page - 1)).limit(page_size)
    ).all()
    features = LINE_FEATURES[dataset.line or "expert"]
    items = []
    for member in members:
        row = {
            "commit_hash": member.commit_hash,
            "author_name": member.author_name or "",
            "author_date_unix_timestamp": int(member.authored_at.timestamp()) if member.authored_at else "",
            "author_email": member.author_email or "",
            "author_date": iso(member.authored_at),
            "commit_message": member.message or "",
            "contains_bug": bool(member.is_bug_inducing) if member.is_bug_inducing is not None else None,
        }
        values = member.feature_json or []
        for index, name in enumerate(features):
            row[name] = values[index] if index < len(values) else 0
        items.append(row)
    patch_ids = {member.commit_hash: member.patch_id for member in members if member.patch_id}
    return {"items": items, "total": total, "page": page, "page_size": page_size, "patch_ids": patch_ids}


def prediction_algorithm(dataset: Dataset) -> str | None:
    if dataset.manifest_path:
        path = artifacts.resolve(dataset.manifest_path)
        if path.is_file():
            return artifacts.read_json(path).get("algorithm")
    return None


def export_rows(db: Session, dataset: Dataset) -> tuple[list[str], list[dict]]:
    if dataset.source_type == "prediction":
        columns = expected_columns(dataset.line or "expert") + PREDICTION_EXTRA_COLUMNS
        algorithm = prediction_algorithm(dataset)
        predictions = db.scalars(select(Prediction).where(Prediction.dataset_id == dataset.dataset_id).order_by(Prediction.commit_hash)).all()

        commit_rows = {}
        ids = [p.commit_id for p in predictions if p.commit_id]
        if ids:
            for commit in db.scalars(select(Commit).where(Commit.commit_id.in_(ids))).all():
                commit_rows[commit.commit_id] = commit
        rows = []
        for item in predictions:
            commit = commit_rows.get(item.commit_id)
            base = expected_columns(dataset.line or "expert")
            row = {name: "" for name in base}
            row.update({
                "commit_hash": item.commit_hash,
                "author_name": commit.author_name if commit else "",
                "author_date_unix_timestamp": int(commit.authored_at.timestamp()) if commit and commit.authored_at else "",
                "author_email": commit.author_email if commit else "",
                "author_date": iso(commit.authored_at) if commit else "",
                "commit_message": commit.message if commit else "",
                "contains_bug": bool(item.actual_label) if item.actual_label is not None else "",
                "risk_score": float(item.risk_score),
                "predicted_label": item.predicted_label,
                "threshold": float(item.threshold),
                "model_name": item.model_label or item.model_name or "",
                "algorithm": algorithm or "",
            })
            if dataset.line == "expert":
                row["fix"] = ""
            rows.append(row)
        return columns, rows
    columns = expected_columns(dataset.line or "expert")
    rows = member_page(db, dataset, 1, max(dataset.sample_count, 1))["items"]
    return columns, rows


def prediction_detail(db: Session, user: User, dataset_id: str, commit_hash: str) -> dict:
    """按已保存的预测数据集读取单条提交详情，不依赖原预测任务。"""
    from data_model import gitops

    dataset = owned(db, user, dataset_id)
    if dataset.source_type != "prediction":
        raise AppError(40001, "仅预测结果数据集提供提交详情")
    row = db.scalar(
        select(Prediction).where(
            Prediction.dataset_id == dataset.dataset_id,
            Prediction.commit_hash == commit_hash.lower(),
        )
    )
    if row is None:
        raise AppError(40401, "提交不存在")
    commit = db.get(Commit, row.commit_id) if row.commit_id else None
    repo_available = False
    if dataset.repo_url:
        try:
            repo_available = gitops.cache_dir(gitops.parse_repo_url(dataset.repo_url)).exists()
        except ValueError:
            repo_available = False
    return {
        "commit_hash": row.commit_hash,
        "commit_message": commit.message if commit else "",
        "author_name": commit.author_name if commit else "",
        "author_date": iso(commit.authored_at) if commit and commit.authored_at else None,
        "line": dataset.line or "expert",
        "model": row.model_label or row.model_name,
        "threshold": float(row.threshold),
        "risk_score": float(row.risk_score),
        "predicted_label": int(row.predicted_label),
        "actual_label": row.actual_label,
        "repo_available": repo_available,
    }


def prediction_feature_rows(db: Session, dataset: Dataset) -> tuple[list[str], list[dict]]:
    """按数据集取出特征行，供解释使用；未存特征值的老数据集返回空列表。"""
    features = LINE_FEATURES[dataset.line or "expert"]
    rows = db.scalars(
        select(Prediction).where(Prediction.dataset_id == dataset.dataset_id).order_by(Prediction.commit_hash)
    ).all()
    items = []
    for item in rows:
        if not item.feature_json:
            continue
        values = list(item.feature_json)
        row = {name: (values[index] if index < len(values) else 0) for index, name in enumerate(features)}
        row["commit_hash"] = item.commit_hash
        row["model_name"] = item.model_name
        items.append(row)
    return features, items
