# === AI 辅助说明 ===
# 本文件共 6 条测试用例（参数化展开后统计）
# [AI生成]：4 条（用例骨架与 Git Stub 配置由大模型生成，人工逐条复核断言后原样采纳）
# [AI生成-人工修改]：1 条（人工补充"已有标签不被后一个修复提交覆盖"的核心断言）
# [手写]：1 条（blame 抛 GitCommandError 时跳过该区间的异常分支由人工补充）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_features_predict_01.md
# 人工审核：2026-12-03 逐条对照 szz.py 复核，记录见 ../review_record.md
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
# 人工修改：原来的用例只有单个修复提交，无法验证"已有标签不被覆盖"这句注释，
# 现改为两个修复提交都回溯到同一引入提交，断言标签保留首个修复提交。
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
