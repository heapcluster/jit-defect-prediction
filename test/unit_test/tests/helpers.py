"""单元测试数据构造器。"""
from __future__ import annotations

from types import SimpleNamespace

from app.constants import EXPERT_FEATURES

HASH_A = "a" * 40
HASH_B = "b" * 40
TIMESTAMP = 1704153600  # 2024-01-02T00:00:00Z
AUTHOR_DATE = "2024-01-02T00:00:00+00:00"


def valid_expert_row(
    commit_hash: str = HASH_A,
    contains_bug: int | str = 1,
    fix: int | str = 0,
    timestamp: int = TIMESTAMP,
    author_date: str = AUTHOR_DATE,
    message: str = "change files",
) -> dict:
    """构造一条满足专家线契约的合法数据行。"""
    row = {
        "commit_hash": commit_hash,
        "author_name": "Alice",
        "author_date_unix_timestamp": timestamp,
        "author_email": "alice@example.com",
        "author_date": author_date,
        "commit_message": message,
        "fix": fix,
        "contains_bug": contains_bug,
    }
    for name in EXPERT_FEATURES:
        if name != "fix":
            row[name] = 1
    return row


class FakeContext:
    """JobContext 的 Stub，仅记录调用，不访问数据库或文件系统。"""

    def __init__(self, params: dict, user_id: str = "u_1", job_id: str = "job_1") -> None:
        self.params = params
        self.user_id = user_id
        self.job_id = job_id
        self.calls: list[tuple] = []
        self.output: dict | None = None

    def set_total(self, total: int) -> None:
        self.calls.append(("set_total", total))

    def update(self, force: bool = False) -> None:
        self.calls.append(("update", force))

    def set_done(self, done: int) -> None:
        self.calls.append(("set_done", done))

    def set_output(self, ref: dict) -> None:
        self.calls.append(("set_output", ref))
        self.output = ref


class FakeSession:
    """数据库 Session 的 Stub。"""

    def __init__(self, user_id: str = "u_1") -> None:
        self.user = SimpleNamespace(user_id=user_id)

    def get(self, _model, _key):
        return self.user

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False
