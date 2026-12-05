# === AI 辅助说明 ===
# 本文件共 6 条测试用例（参数化展开后统计）
# [AI生成]：4 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工补了"已有标签不被覆盖"的检查）
# [手写]：1 条（提交查询失败时该怎么处理，人工补的用例）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_features_predict_01.md
# 人工审核：2026-12-03 逐条对着源码核过，记录见 ../review_record.md
"""SZZ 打标单元测试（Git 仓库使用 Stub，禁止访问真实仓库）。"""
from __future__ import annotations

from types import SimpleNamespace

from git.exc import GitCommandError

from data_model import szz

INTRO = "c" * 40
FIX = "d" * 40
PARENT = "e" * 40
OTHER = "f" * 40


class FakeParent:
    def __init__(self, items):
        self.hexsha = PARENT
        self.items = items

    def diff(self, _commit, create_patch=False):
        return self.items


class FakeGit:
    def __init__(self, intro: str = INTRO) -> None:
        self.intro = intro
        self.calls: list[tuple] = []

    def blame(self, *args):
        self.calls.append(args)
        return f"{self.intro} 1 old line\n{self.intro} 2 old line"


def _repo(patch: str, parents: list | None = None, intro: str = INTRO):
    parent = FakeParent([SimpleNamespace(a_path="src/a.py", b_path="src/a.py", diff=patch.encode())])
    commit = SimpleNamespace(hexsha=FIX, parents=parents if parents is not None else [parent])
    git = FakeGit(intro)
    return SimpleNamespace(commit=lambda _hash: commit, git=git), git


# [AI生成] 正常/边界：解析带 count 与省略 count 的删除行区间
def test_removed_ranges_parses_hunk_headers():
    patch = "\n".join([
        "diff --git a/src/a.py b/src/a.py",
        "@@ -10,3 +10,2 @@",
        "-old1",
        "+new1",
        "@@ -20 +20 @@",
        "-old2",
        " context",
    ])

    assert szz._removed_ranges(patch) == [(10, 12), (20, 20)]


# [AI生成] 边界/异常：无删除行与新增-only hunk 返回空列表
def test_removed_ranges_ignores_non_removal_hunks():
    patch = "\n".join([
        "@@ -5,0 +6,0 @@",
        "+added",
        "plain context line",
    ])

    assert szz._removed_ranges(patch) == []


# [AI生成] 正常输入：修复提交回溯到引入提交
def test_introducing_commits_traces_blame_result():
    repo, git = _repo("@@ -5,2 +5,1 @@\n-old\n+new\n")

    assert szz.introducing_commits(repo, FIX) == {INTRO}
    assert git.calls and "-L5,6" in git.calls[0]


# [AI生成] 异常输入：无效提交或根提交返回空集合
def test_introducing_commits_returns_empty_for_invalid_or_root_commit():
    bad_repo = SimpleNamespace(commit=lambda _hash: (_ for _ in ()).throw(GitCommandError("bad")))
    assert szz.introducing_commits(bad_repo, FIX) == set()

    root_repo, _ = _repo("@@ -5 +5 @@\n-old\n+new\n", parents=[])
    assert szz.introducing_commits(root_repo, FIX) == set()


# [AI生成-人工修改] 正常/边界：只对样本内提交打标且不覆盖已有标签
# 人工改成两个修复提交指向同一处，确认已有标签不会被后一个覆盖。
def test_label_commits_marks_bug_inducing_commits(monkeypatch):
    second_fix = "1" * 40
    monkeypatch.setattr(
        szz,
        "introducing_commits",
        lambda _repo, fix: {INTRO} if fix in (FIX, second_fix) else set(),
    )

    labels = szz.label_commits(object(), [INTRO, OTHER], [FIX, second_fix])

    assert labels[INTRO] == {"is_bug_inducing": 1, "fix_commit_hash": FIX}
    assert labels[OTHER] == {"is_bug_inducing": 0, "fix_commit_hash": None}
    # 样本外的引入提交不应出现在结果里
    assert set(labels) == {INTRO, OTHER}


# [手写] 异常输入：blame 失败时跳过该区间，不中断其它区间的回溯
class _FailingGit:
    def blame(self, *args):
        raise GitCommandError("blame failed")


def test_introducing_commits_skips_failed_blame():
    parent = FakeParent([
        SimpleNamespace(a_path="src/a.py", b_path="src/a.py", diff=b"@@ -5,2 +5,1 @@\n-old\n+new\n"),
    ])
    commit = SimpleNamespace(hexsha=FIX, parents=[parent])
    repo = SimpleNamespace(commit=lambda _hash: commit, git=_FailingGit())

    assert szz.introducing_commits(repo, FIX) == set()
