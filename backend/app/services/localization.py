"""缺陷定位：读取本地仓库缓存，定位高风险改动行并给出修复建议。"""

from __future__ import annotations

import math

from app.errors import AppError
from app.models import User
from app.services import predict
from app.services.repair_advice import enrich_suggestions
from data_model import gitops

NOISE = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "go.sum", "Cargo.lock"}
RISKY = ("[", ".get(", "None", "null", "==", "!=", "except", "return")
SIZE_CAP = 100


def _file_score(changed: list[dict]) -> float:
    """文件可疑度：改动规模与风险关键字密度各占一半。

    规模按 log1p 压缩并以 100 行封顶；密度是含风险关键字的改动行占比。
    """
    size = min(1.0, math.log1p(len(changed)) / math.log1p(SIZE_CAP))
    risky = sum(1 for line in changed if any(token in line["content"] for token in RISKY)) / len(changed)
    return round(0.5 * size + 0.5 * risky, 3)


def _suggestion(kind: str, content: str) -> str:
    if kind == "removed":
        return "确认删除的逻辑是否有替代实现，并检查调用方是否仍依赖该分支。"
    if any(token in content for token in RISKY):
        return "补充空值、越界与异常判断，避免直接下标或宽泛捕获。"
    return "为该改动补充单元测试，覆盖正常、异常与回滚路径。"


def _localize_repo(repo_url: str, commit_hash: str) -> dict:
    try:
        info = gitops.parse_repo_url(repo_url)
    except ValueError as exc:
        raise AppError(40001, str(exc)) from exc
    from git import Repo

    path = gitops.cache_dir(info)
    if not path.exists():
        raise AppError(40901, "本地仓库缓存不可用", {"reason": "commit_missing"})
    repo = Repo(path)
    try:
        commit = repo.commit(commit_hash)
    except Exception:  # noqa: BLE001
        raise AppError(40901, "本地仓库缓存缺少该提交", {"reason": "commit_missing"}) from None
    hunks = gitops.diff_hunks(commit)
    files = []
    for file, lines in hunks.items():
        if file in NOISE:
            continue
        changed = [line for line in lines if line["type"] != "context"]
        if not changed:
            continue
        score = _file_score(changed)
        entries = []
        for line in lines[:200]:
            is_changed = line["type"] != "context"
            suspicious = is_changed and any(token in line["content"] for token in RISKY)
            entries.append({
                "no": line["no"],
                "type": line["type"],
                "content": line["content"][:400],
                "suspicious": suspicious,
                "suggestion": _suggestion(line["type"], line["content"]) if suspicious else "",
            })
        files.append({"path": file, "suspicious_score": score, "lines": entries})
    files.sort(key=lambda item: item["suspicious_score"], reverse=True)
    enrich_suggestions(files)
    return {"files": files}


def localize(db, user: User, job_id: str, commit_hash: str) -> dict:
    _, _, ref = predict.resolve_rows(db, user, job_id)
    repo_info = ref.get("repo") or {}
    if not repo_info.get("repo_url"):
        raise AppError(40901, "该结果缺少仓库信息，无法定位", {"reason": "no_repo"})
    return _localize_repo(repo_info["repo_url"], commit_hash)


def localize_dataset(db, user: User, dataset_id: str, commit_hash: str) -> dict:
    """按已保存的预测数据集定位，不依赖原预测任务。"""
    from app.services import datasets

    dataset = datasets.owned(db, user, dataset_id)
    if dataset.source_type != "prediction":
        raise AppError(40001, "仅预测结果数据集提供缺陷定位")
    if not dataset.repo_url:
        raise AppError(40901, "该结果缺少仓库信息，无法定位", {"reason": "no_repo"})
    return _localize_repo(dataset.repo_url, commit_hash)
