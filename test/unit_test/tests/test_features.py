# === AI 辅助说明 ===
# 本文件共 14 条测试用例（参数化展开后统计）
# [AI生成]：13 条（用例骨架与 Git Stub 配置由大模型生成，人工逐条复核断言后原样采纳）
# [AI生成-人工修改]：0 条
# [手写]：1 条（_History.recent_count 的 90 天窗口边界由人工补充）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_features_predict_01.md
# 人工审核：2026-12-03 逐条对照 features.py 复核，记录见 ../review_record.md
"""特征提取纯逻辑单元测试（Git 依赖全部 Stub）。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.constants import EXPERT_FEATURES
from data_model import features as feature_lib

from helpers import HASH_A, HASH_B


# [AI生成] 正常/边界/异常：修复关键词识别
@pytest.mark.parametrize(
    ("message", "expected"),
    [("fix login bug", 1), ("BUGS in parser", 1), ("refactor module", 0), ("", 0)],
    ids=["lower_fix", "upper_bug", "no_keyword", "empty"],
)
def test_is_fix_detects_keywords(message, expected):
    assert feature_lib._is_fix(message) == expected


# [AI生成] 正常/边界：子系统路径归一化
@pytest.mark.parametrize(
    ("path", "expected"),
    [("src/app.py", "src"), ("src\\app.py", "src"), ("README.md", "(root)")],
    ids=["unix_path", "windows_path", "root_file"],
)
def test_subsystem_extracts_first_segment(path, expected):
    assert feature_lib._subsystem(path) == expected


# [AI生成] 正常/边界：权重熵计算
@pytest.mark.parametrize(
    ("weights", "expected"),
    [([1, 1], 1.0), ([2, 1, 1], 1.5), ([4, 0], 0.0), ([], 0.0)],
    ids=["uniform_two", "skewed_three", "single_class", "empty"],
)
def test_entropy_values(weights, expected):
    assert feature_lib._entropy(weights) == pytest.approx(expected)


# [AI生成] 边界输入：entrophy 别名映射与缺失特征补 0
def test_feature_vector_maps_alias_and_defaults():
    features = {"fix": 1, "entropy": 0.875, "ns": 3}

    vector = feature_lib.feature_vector(features)

    assert len(vector) == len(EXPERT_FEATURES)
    assert vector[EXPERT_FEATURES.index("fix")] == 1.0
    assert vector[EXPERT_FEATURES.index("entrophy")] == 0.875
    assert vector[EXPERT_FEATURES.index("ns")] == 3.0
    assert vector[EXPERT_FEATURES.index("nd")] == 0.0


# [手写] 边界输入：90 天窗口右边界（第 90 天计入、跨过 1 天后剔除）
def test_recent_count_respects_ninety_day_window():
    t0 = datetime(2024, 1, 1, tzinfo=timezone.utc)
    history = feature_lib._History()
    history.author_recent.extend([
        (t0, "dev@example.com"),
        (t0 + timedelta(days=90), "dev@example.com"),
        (t0 + timedelta(days=91), "dev@example.com"),
        (t0 + timedelta(days=5), "other@example.com"),
    ])

    assert history.recent_count("dev@example.com", t0 + timedelta(days=90)) == 3
    assert history.recent_count("dev@example.com", t0 + timedelta(days=91)) == 2
    assert history.recent_count("ghost@example.com", t0 + timedelta(days=91)) == 0


def _commit(hexsha: str, when: datetime, email: str, message: str) -> SimpleNamespace:
    return SimpleNamespace(
        hexsha=hexsha,
        authored_datetime=when,
        message=message,
        author=SimpleNamespace(email=email, name=email),
    )


# [AI生成] 正常输入：基于 Stub 历史计算 14 维专家特征
def test_features_from_state_uses_only_prior_history(monkeypatch):
    t0 = datetime(2024, 1, 1, tzinfo=timezone.utc)
    first = _commit(HASH_A, t0, "dev@example.com", "initial")
    second = _commit(HASH_B, t0 + timedelta(days=10), "dev@example.com", "fix login bug")
    stats = {HASH_A: {"src/a.py": (1, 0, 1)}, HASH_B: {"src/a.py": (2, 1, 3)}}
    monkeypatch.setattr(feature_lib.gitops, "file_diff_stats", lambda commit: stats[commit.hexsha])
    monkeypatch.setattr(feature_lib.gitops, "local_datetime", lambda value: value)

    history = feature_lib._History()
    history.update(first, ["src/a.py"], {"src"})
    result = feature_lib._features_from_state(second, history)

    assert result["ns"] == 1.0
    assert result["nd"] == 1.0
    assert result["nf"] == 1.0
    assert result["la"] == 2.0
    assert result["ld"] == 1.0
    assert result["lt"] == 3.0
    assert result["fix"] == 1
    assert result["ndev"] == 1.0
    assert result["age"] == 10.0
    assert result["nuc"] == 1.0
    assert result["exp"] == 1.0
    assert result["rexp"] == 1.0
    assert result["sexp"] == 1.0
