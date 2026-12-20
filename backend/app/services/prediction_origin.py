"""预测页的只读来源提示。无法追溯的输入不参与判断。"""

import csv
import re

from sqlalchemy import select

from app.errors import AppError
from app.models import Dataset, DatasetCommit, Job, Model
from app.services import uploads
from app.utils import loads


def _root(db, owner, dataset):
    seen = set()
    while dataset and dataset.owner_user_id == owner and dataset.dataset_id not in seen:
        seen.add(dataset.dataset_id)
        if not dataset.parent_dataset_id:
            return dataset
        dataset = db.get(Dataset, dataset.parent_dataset_id)
    return None


def _file_dataset(db, owner, file_id, page):
    if not re.fullmatch(r"file_[0-9a-f]+", file_id):
        return None
    try:
        meta, path = uploads.read_import(owner, file_id)
    except AppError:
        return None
    if meta.get("page") != page or meta.get("role") != "data":
        return None
    owned = select(Dataset).where(
        Dataset.owner_user_id == owner, Dataset.source_type != "prediction"
    ).order_by(Dataset.created_at.desc())
    if meta.get("sha256"):
        original = db.scalar(owned.where(Dataset.repo_name == "external/" + meta["sha256"],
                                         Dataset.source_type == "upload").limit(1))
        if original:
            return original
    # 重新导出的 CSV / Excel 字节可能改变，按完整提交集合识别已保存的数据集。
    candidates = db.scalars(owned.where(Dataset.sample_count == meta.get("row_count"))).all()
    if not candidates:
        return None
    with path.open(encoding="utf-8-sig", newline="") as handle:
        hashes = {row["commit_hash"].strip().lower() for row in csv.DictReader(handle)}
    if not hashes or len(hashes) != meta["row_count"]:
        return None
    match = None
    for candidate in candidates:
        ids = db.scalars(select(DatasetCommit.commit_hash).where(
            DatasetCommit.dataset_id == candidate.dataset_id))
        if hashes != set(ids):
            continue
        if match and match.repo_name != candidate.repo_name:
            return None
        match = match or candidate
    return match


def _notice(train, target):
    if not train or not target or not train.repo_name or not target.repo_name:
        return None
    if train.repo_name.casefold() == target.repo_name.casefold() and train.platform == target.platform:
        return None
    if train.repo_url and target.repo_url:
        same_name = train.repo_name.casefold() == target.repo_name.casefold()
        left = train.repo_url if same_name else train.repo_name
        right = target.repo_url if same_name else target.repo_name
        return (f"当前模型训练于 {left}，预测数据来自 {right}。"
                "这是跨项目预测，数据分布差异可能影响模型表现。")
    # external/ 后面是文件指纹，不是项目标识。
    if train.name != target.name:
        return (f"训练数据来自「{train.name}」，预测数据来自「{target.name}」。"
                "请核对项目来源，跨项目预测可能影响模型表现。")
    return None


def project_notice(db, user, model_name, source):
    owner = user.user_id
    model = db.get(Model, model_name)
    if not model or model.owner_user_id != owner:
        return None
    train = db.get(Dataset, model.train_dataset_id) if model.train_dataset_id else None
    if not train and model.version_key.startswith("job_"):
        job = db.get(Job, model.version_key)
        if job and job.owner_user_id == owner and job.kind == "train":
            spec = (loads(job.params_json, {}) or {}).get("source") or {}
            if spec.get("kind") == "file":
                train = _file_dataset(db, owner, spec["id"], "train")
    if not train:
        return None
    if source.kind == "dataset":
        target = db.get(Dataset, source.id)
    elif source.kind == "file":
        target = _file_dataset(db, owner, source.id, "predict")
    else:
        return None
    if target and target.source_type == "split" and target.job_id == model.version_key:
        return None
    return _notice(_root(db, owner, train), _root(db, owner, target))
