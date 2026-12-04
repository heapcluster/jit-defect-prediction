"""集成测试公共夹具：独立数据库、假 Git、进程内 HTTP 客户端。"""
from __future__ import annotations

import atexit
import csv
import io
import sys

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
import threading
import types
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from sqlalchemy import create_engine, event

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
for _path in (str(ROOT), str(BACKEND)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

# 离线环境没有 GitPython，Git 相关调用全部用最小假实现隔离。
if "git" not in sys.modules:
    _git = types.ModuleType("git")
    _git.Repo = type("Repo", (), {})
    _git_exc = types.ModuleType("git.exc")
    _git_exc.GitCommandError = type("GitCommandError", (Exception,), {})
    _git.exc = _git_exc
    sys.modules["git"] = _git
    sys.modules["git.exc"] = _git_exc

if "data_model.gitops" not in sys.modules:
    _ops = types.ModuleType("data_model.gitops")
    _ops.parse_repo_url = lambda url: {"repo_url": url}
    _ops.cache_dir = lambda info: Path("/nonexistent-git-cache")
    _ops.local_datetime = lambda value: value
    _ops.file_diff_stats = lambda commit: {}
    sys.modules["data_model.gitops"] = _ops

from app import config  # noqa: E402

_TMP = TemporaryDirectory(prefix=".tmp-", dir=Path(__file__).resolve().parent)
_TMP_ROOT = Path(_TMP.name)
config.UPLOADS_DIR = _TMP_ROOT / "uploads"
config.OUTPUTS_DIR = _TMP_ROOT / "outputs"
config.DATASETS_DIR = _TMP_ROOT / "datasets"
config.MODELS_DIR = _TMP_ROOT / "models"
config.EVALUATIONS_DIR = _TMP_ROOT / "evaluations"
config.REPOS_DIR = _TMP_ROOT / "repos"
for _dir in (config.UPLOADS_DIR, config.OUTPUTS_DIR, config.DATASETS_DIR,
             config.MODELS_DIR, config.EVALUATIONS_DIR, config.REPOS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

from app import db as db_module  # noqa: E402

DB_FILE = _TMP_ROOT / "integration.db"
ENGINE = create_engine(f"sqlite:///{DB_FILE}", connect_args={"check_same_thread": False})
event.listen(ENGINE, "connect", lambda connection, _record: connection.create_collation(
    "utf8mb4_bin", lambda left, right: (left > right) - (left < right)
))
db_module.configure_engine(ENGINE)
_TMP._finalizer.detach()
atexit.register(lambda: (ENGINE.dispose(), _TMP.cleanup()))

from app.cli import seed_algorithms  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, Dataset, DatasetCommit, Model, ModelArtifact, User  # noqa: E402
from app.services import jobs as job_service  # noqa: E402
from app.utils import new_id, now  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.constants import EXPERT_COLUMNS, FEATURE_VERSION  # noqa: E402

HASH = [f"{index:040x}" for index in range(1, 41)]
REPO_NAME = "demo/repo"


def _expert_row(index: int) -> dict:
    return {
        "commit_hash": HASH[index],
        "author_name": f"dev{index}",
        "author_date_unix_timestamp": 1704153600 + index * 86400,
        "author_email": f"dev{index}@example.com",
        "author_date": f"2024-01-{((index + 1) % 28) + 1:02d}T00:00:00+00:00",
        "commit_message": "fix login bug" if index == 1 else "change files",
        "fix": 0,
        "contains_bug": index % 2,
        "ns": 1, "nd": 1, "nf": 1, "entrophy": 1.0, "la": 2, "ld": 1,
        "lt": 3, "ndev": 1, "age": 1, "nuc": 1, "exp": 1, "rexp": 1, "sexp": 1,
    }


@pytest.fixture(autouse=True)
def isolated_backend(monkeypatch):
    """每个用例一套干净的表，后台任务同步跑完，产物写到临时目录。"""
    Base.metadata.drop_all(ENGINE)
    Base.metadata.create_all(ENGINE)
    seed_algorithms()
    monkeypatch.setattr(
        job_service.manager,
        "start",
        lambda job_id, handler: job_service.manager._run(job_id, handler, threading.Event()),
    )
    yield


def _make_user(username: str) -> TestClient:
    with db_module.SessionLocal() as session:
        session.add(User(
            user_id=new_id("user"), username=username, password="pass123",
            display_name=username, status="active", created_at=now(),
        ))
        session.commit()
    client = TestClient(app)
    response = client.post("/api/auth/login", json={"username": username, "password": "pass123"})
    assert response.status_code == 200, response.text
    return client


@pytest.fixture()
def client():
    return _make_user("tester")


@pytest.fixture()
def other_client():
    return _make_user("someone-else")


@pytest.fixture()
def unauthenticated():
    return TestClient(app)


@pytest.fixture()
def expert_rows():
    return [_expert_row(index) for index in range(4)]


@pytest.fixture()
def expert_csv(expert_rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=EXPERT_COLUMNS)
    writer.writeheader()
    writer.writerows(expert_rows)
    return buffer.getvalue().encode("utf-8")


@pytest.fixture()
def train_csv():
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=EXPERT_COLUMNS)
    writer.writeheader()
    for index in range(20):
        writer.writerow(_expert_row(index))
    return buffer.getvalue().encode("utf-8")


@pytest.fixture()
def model_bytes():
    features = np.arange(280, dtype=float).reshape(20, 14) / 280
    model = LogisticRegression(max_iter=500).fit(features, np.arange(20) % 2)
    buffer = io.BytesIO()
    joblib.dump(model, buffer)
    return buffer.getvalue()


@pytest.fixture()
def dataset_id(expert_rows):
    """直接造一份已入库的专家线数据集，供数据集/预检/评估接口使用。"""
    with db_module.SessionLocal() as session:
        user = session.query(User).filter_by(username="tester").one()
        dataset = Dataset(
            dataset_id=new_id("dataset"), name="集成测试数据", owner_user_id=user.user_id,
            line="expert", source_type="upload", sample_count=len(expert_rows),
            pos_count=sum(row["contains_bug"] for row in expert_rows),
            neg_count=len(expert_rows) - sum(row["contains_bug"] for row in expert_rows),
            status="available", repo_name=REPO_NAME, repo_url="https://github.com/demo/repo",
            branch="main", feature_version=FEATURE_VERSION["expert"], created_at=now(),
        )
        session.add(dataset)
        session.flush()
        from app.services.datasets import _insert_members
        _insert_members(session, dataset, expert_rows, "expert")
        session.commit()
        return dataset.dataset_id
