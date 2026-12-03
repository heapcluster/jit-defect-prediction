# === AI 辅助说明 ===
# 本文件共 12 条测试用例（参数化展开后统计）
# [AI生成]：10 条（用例骨架与 Mock 配置由大模型生成，人工逐条复核核心预测断言后原样采纳）
# [AI生成-人工修改]：1 条（人工补充输出行 threshold 列取值与请求阈值一致的断言）
# [手写]：1 条（模型类型非法的预检分支由人工补充）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：prompts/unit_backend_metrics_predict_01.md
# 人工审核：2026-12-03 逐条对照 predict.py 复核，记录见 ../review_record.md
"""模型预测逻辑单元测试（数据库、模型文件与推理全部 Mock）。"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from app import db as db_module
from app.constants import EXPERT_COLUMNS, EXPERT_FEATURES, PREDICTION_EXTRA_COLUMNS, SEMANTIC_FEATURES
from app.errors import AppError
from app.services import predict

from helpers import FakeContext, FakeSession, HASH_A, HASH_B, valid_expert_row

FEATURE_VERSION = "kamei14-v2"


def _source(rows: list[dict] | None = None) -> dict:
    return {
        "columns": list(EXPERT_COLUMNS),
        "rows": rows if rows is not None else [valid_expert_row(HASH_A), valid_expert_row(HASH_B)],
        "line": "expert",
        "feature_version": FEATURE_VERSION,
        "has_label": True,
        "parent_dataset_id": None,
        "repo": {},
    }


def _patch_valid_model(monkeypatch, source: dict, line: str = "expert", version: str = FEATURE_VERSION) -> None:
    monkeypatch.setattr(predict, "_load_source", lambda *args, **kwargs: source)
    model = SimpleNamespace(n_features_in_=len(EXPERT_FEATURES))
    model_row = SimpleNamespace(line=line, feature_version=version)
    monkeypatch.setattr(predict, "load_saved_model", lambda *args, **kwargs: (model, model_row, None))


def _patch_run_dependencies(monkeypatch, tmp_path, scores, captured: dict) -> None:
    source = _source()
    monkeypatch.setattr(predict, "_load_source", lambda *args, **kwargs: source)
    model = SimpleNamespace(n_features_in_=len(EXPERT_FEATURES))
    model_row = SimpleNamespace(model_name="expert-model", feature_version=FEATURE_VERSION, line="expert")
    monkeypatch.setattr(predict, "load_saved_model", lambda *args, **kwargs: (model, model_row, None))
    monkeypatch.setattr(predict.ml, "predict_scores", lambda _model, _X: np.asarray(scores, dtype=float))
    monkeypatch.setattr(db_module, "SessionLocal", lambda: FakeSession("u_1"))
    monkeypatch.setattr(predict.artifacts, "output_dir", lambda _user_id, _job_id: tmp_path)
    monkeypatch.setattr(predict.artifacts, "file_sha256", lambda _path: "sha256")
    monkeypatch.setattr(predict.artifacts, "rel", lambda path: str(path))

    def _write_csv(path, columns, rows):
        captured["columns"] = columns
        captured["rows"] = rows
        path.write_text("csv", encoding="utf-8")

    monkeypatch.setattr(predict.artifacts, "write_csv", _write_csv)
    monkeypatch.setattr(
        predict.artifacts,
        "write_manifest",
        lambda path, _manifest: path.write_text("{}", encoding="utf-8"),
    )


# [AI生成] 正常/边界：按数据线返回特征列清单
def test_features_returns_line_specific_columns():
    assert predict._features("expert") == EXPERT_FEATURES
    assert predict._features("semantic") == SEMANTIC_FEATURES


# [AI生成] 正常/边界：模型特征数从 TorchModel / sklearn 模型 / 普通对象读取
def test_feature_count_reads_supported_model_types(monkeypatch):
    class TorchLike:
        input_dim = 7

    monkeypatch.setattr(predict.ml, "TorchModel", TorchLike)

    assert predict._feature_count(TorchLike()) == 7
    assert predict._feature_count(SimpleNamespace(n_features_in_=14)) == 14
    assert predict._feature_count(SimpleNamespace()) is None


# [AI生成] 正常输入：合法已保存模型通过启动前校验
def test_preflight_accepts_valid_saved_model(monkeypatch):
    _patch_valid_model(monkeypatch, _source())

    params = {"threshold": 0.35, "model": {"kind": "saved", "name": "expert-model"}}
    count = predict.preflight(object(), object(), params)

    assert count == 2


@pytest.mark.parametrize(
    ("line", "version", "params", "rows", "expected_code"),
    [
        ("semantic", FEATURE_VERSION, {"threshold": 0.5}, None, 40001),
        ("expert", "old-version", {"threshold": 0.5}, None, 42201),
        ("expert", FEATURE_VERSION, {"threshold": -0.1}, None, 40001),
        ("expert", FEATURE_VERSION, {"threshold": 0.5}, [], 40901),
    ],
    ids=["line_mismatch", "version_mismatch", "bad_threshold", "empty_rows"],
)
def test_preflight_rejects_inconsistent_inputs(monkeypatch, line, version, params, rows, expected_code):
    _patch_valid_model(monkeypatch, _source(rows), line=line, version=version)

    call_params = {"model": {"kind": "saved", "name": "expert-model"}, **params}
    with pytest.raises(AppError) as exc:
        predict.preflight(object(), object(), call_params)

    assert exc.value.code == expected_code


# [AI生成] 正常/边界：公开行结果的类型归一化与缺失值处理
def test_public_row_normalizes_types_and_missing_values():
    row = {
        "commit_hash": "A" * 40,
        "commit_message": "msg",
        "author_name": "Alice",
        "author_date": "2024-01-02T00:00:00Z",
        "contains_bug": "true",
        "risk_score": None,
        "predicted_label": "1",
    }

    result = predict.public_row(row)

    assert result["commit_hash"] == "A" * 40
    assert result["contains_bug"] == 1
    assert result["risk_score"] == 0.0
    assert result["predicted_label"] == 1

    empty = predict.public_row({})
    assert empty["commit_hash"] == ""
    assert empty["contains_bug"] is None
    assert empty["risk_score"] == 0.0
    assert empty["predicted_label"] == 0


# [AI生成-人工修改] 正常输入：阈值判定、风险分数范围与汇总数量正确
# 人工修改：补充 threshold 列落盘取值断言（原来只断言列名存在，没有断言取值）。
def test_run_predict_applies_threshold_and_isolates_dependencies(monkeypatch, tmp_path):
    captured: dict = {}
    _patch_run_dependencies(monkeypatch, tmp_path, [0.49, 0.75], captured)
    ctx = FakeContext({"source": {"kind": "dataset"}, "model": {"kind": "saved", "name": "expert-model"}, "threshold": 0.5})

    predict.run_predict(ctx)

    output_rows = captured["rows"]
    assert [row["risk_score"] for row in output_rows] == [0.49, 0.75]
    assert [row["predicted_label"] for row in output_rows] == [0, 1]
    assert all(0 <= row["risk_score"] <= 1 for row in output_rows)
    assert all(row["threshold"] == 0.5 for row in output_rows)
    assert set(PREDICTION_EXTRA_COLUMNS).issubset(captured["columns"])
    assert ctx.output["row_count"] == 2
    assert ctx.output["summary"] == {"total": 2, "pos": 1, "neg": 1}


# [手写] 异常输入：模型类型不是 saved/uploaded 时必须在预检阶段拒绝
def test_preflight_rejects_unknown_model_kind(monkeypatch):
    _patch_valid_model(monkeypatch, _source())

    with pytest.raises(AppError) as exc:
        predict.preflight(object(), object(), {"model": {"kind": "bogus"}, "threshold": 0.5})

    assert exc.value.code == 40001
    assert exc.value.message == "模型类型非法"


# [AI生成] 异常输入：推理失败必须包装为统一业务错误
def test_run_predict_wraps_inference_failure(monkeypatch, tmp_path):
    captured: dict = {}
    _patch_run_dependencies(monkeypatch, tmp_path, [0.49, 0.75], captured)

    def _raise(_model, _X):
        raise RuntimeError("model crashed")

    monkeypatch.setattr(predict.ml, "predict_scores", _raise)
    ctx = FakeContext({"source": {"kind": "dataset"}, "model": {"kind": "saved", "name": "expert-model"}, "threshold": 0.5})

    with pytest.raises(AppError) as exc:
        predict.run_predict(ctx)

    assert exc.value.code == 50301
    assert "model crashed" in exc.value.message


# [AI生成] 异常输入：阈值越界时不得调用模型推理
def test_run_predict_rejects_invalid_threshold(monkeypatch, tmp_path):
    captured: dict = {}
    _patch_run_dependencies(monkeypatch, tmp_path, [0.49, 0.75], captured)
    ctx = FakeContext({"source": {"kind": "dataset"}, "model": {"kind": "saved", "name": "expert-model"}, "threshold": 1.2})

    with pytest.raises(AppError) as exc:
        predict.run_predict(ctx)

    assert exc.value.code == 40001
    assert captured == {}
