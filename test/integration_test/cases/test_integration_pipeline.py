# === AI 辅助说明 ===
# 本文件共 3 条测试用例
# [AI生成]：1 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：2 条（人工改掉两处异步任务的错误假设）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_chain_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""跨模块链路：模型加载 → 预处理 → 推理 → 落库 → 评估 → 历史。"""
from __future__ import annotations

import io

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression


# [AI生成] 完整链路：上传数据与模型，预检后推理，保存结果再评估
def test_full_chain_predict_then_evaluate(client, expert_csv):
    features = np.arange(280, dtype=float).reshape(20, 14) / 280
    model = LogisticRegression(max_iter=500).fit(features, np.arange(20) % 2)
    buffer = io.BytesIO()
    joblib.dump(model, buffer)

    file_id = client.post(
        "/api/predict/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    ).json()["data"]["file_id"]
    model_ref = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", buffer.getvalue(), "application/octet-stream")},
        data={"line": "expert"},
    ).json()["data"]["model_ref"]

    precheck = client.post("/api/predict/precheck", json={"dataset_id": "ds_not_exists"})
    assert precheck.status_code == 404

    started = client.post("/api/predict/run", json={
        "source": {"kind": "file", "id": file_id},
        "model": {"kind": "uploaded", "model_ref": model_ref},
        "threshold": 0.5,
    })
    assert started.status_code == 202
    job_id = started.json()["data"]["job_id"]

    rows = client.get(f"/api/predict/results/{job_id}/rows")
    assert rows.status_code == 200
    items = rows.json()["data"]["items"]
    assert len(items) == 4
    assert all(item["predicted_label"] == int(item["risk_score"] >= 0.5) for item in items)

    saved = client.post("/api/predict/save", json={"job_id": job_id, "name": "链路结果集"})
    assert saved.status_code == 200
    dataset_id = saved.json()["data"]["dataset_id"]

    eval_precheck = client.post("/api/evaluate/precheck", json={"dataset_id": dataset_id})
    assert eval_precheck.status_code == 200
    assert eval_precheck.json()["data"]["sample_count"] == 4

    eval_started = client.post("/api/evaluate/run", json={
        "source": {"kind": "dataset", "id": dataset_id},
        "metrics": ["accuracy", "precision", "recall", "f1"],
        "threshold": 0.5,
    })
    assert eval_started.status_code == 202
    eval_job_id = eval_started.json()["data"]["job_id"]

    eval_result = client.get(f"/api/evaluate/results/{eval_job_id}")
    assert eval_result.status_code == 200
    metrics = eval_result.json()["data"]["metrics"]
    assert 0 <= metrics["accuracy"] <= 1

    history = client.post("/api/evaluate/save", json={
        "job_id": eval_job_id, "name": "链路评估记录",
    })
    assert history.status_code == 200
    assert client.get("/api/evaluate/history").json()["data"]["total"] == 1


# [AI生成-人工修改] 边界：链路中模型与数据线不一致时在预检阶段拦住
# 人工核对：这个错误是同步返回的，不是后台任务失败。
def test_chain_rejects_mixed_lines(client, expert_csv, model_bytes):
    file_id = client.post(
        "/api/predict/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    ).json()["data"]["file_id"]
    model_ref = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "expert"},
    ).json()["data"]["model_ref"]

    response = client.post("/api/predict/run", json={
        "source": {"kind": "file", "id": file_id},
        "model": {"kind": "uploaded", "model_ref": model_ref, "line": "semantic"},
        "threshold": 0.5,
    })

    assert response.status_code == 400
    assert response.json()["code"] == 40001


# [AI生成-人工修改] 异常：链路中任一环节失败不产生后续数据（人工改掉了异步任务的错误假设）
def test_chain_broken_source_stops_pipeline(client, model_bytes):
    model_ref = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "expert"},
    ).json()["data"]["model_ref"]

    started = client.post("/api/predict/run", json={
        "source": {"kind": "file", "id": "file_not_exists"},
        "model": {"kind": "uploaded", "model_ref": model_ref},
        "threshold": 0.5,
    })
    assert started.status_code == 404
    assert started.json()["code"] == 40401

    assert client.get("/api/predict/results/job_not_exists/rows").status_code in (404, 409)
    assert client.post(
        "/api/predict/save", json={"job_id": "job_not_exists", "name": "无效"}
    ).status_code in (404, 409)
