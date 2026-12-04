# === AI 辅助说明 ===
# 本文件共 13 条测试用例
# [AI生成]：12 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工改正预检的返回码）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_evaluate_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""评估接口测试：上传预测结果、预检、评估、图表、历史与导出。"""
from __future__ import annotations

import csv
import io

import pytest

from app.constants import EXPERT_COLUMNS


@pytest.fixture()
def prediction_csv(expert_rows):
    columns = EXPERT_COLUMNS + ["risk_score", "predicted_label", "threshold"]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns)
    writer.writeheader()
    for index, row in enumerate(expert_rows):
        writer.writerow({**row, "risk_score": 0.2 + index * 0.2,
                         "predicted_label": index % 2, "threshold": 0.5})
    return buffer.getvalue().encode("utf-8")


@pytest.fixture()
def evaluate_job_id(client, prediction_csv):
    uploaded = client.post(
        "/api/evaluate/import",
        files={"file": ("predictions.csv", prediction_csv, "text/csv")},
    )
    assert uploaded.status_code == 200, uploaded.text
    file_id = uploaded.json()["data"]["file_id"]

    started = client.post("/api/evaluate/run", json={
        "source": {"kind": "file", "id": file_id},
        "metrics": ["accuracy", "precision", "recall", "f1", "auc", "mcc"],
        "threshold": 0.5,
    })
    assert started.status_code == 202, started.text
    return started.json()["data"]["job_id"]


# [AI生成] 正常：上传预测结果返回正负样本与阈值
def test_evaluate_import_ok(client, prediction_csv):
    response = client.post(
        "/api/evaluate/import",
        files={"file": ("predictions.csv", prediction_csv, "text/csv")},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["sample_count"] == 4
    assert data["pos"] == 2
    assert data["neg"] == 2
    assert data["threshold"] == 0.5


# [AI生成] 异常/边界：上传文件不符合预测结果表头
def test_evaluate_import_failures(client, expert_csv):
    missing = client.post("/api/evaluate/import", files={})
    assert missing.status_code in (400, 422)

    wrong = client.post(
        "/api/evaluate/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    )
    assert wrong.status_code == 422
    assert wrong.json()["code"] == 42201


# [AI生成-人工修改] 异常：类型不是预测结果的数据集不能预检（人工按真实返回码改正）
def test_evaluate_precheck(client, dataset_id):
    response = client.post("/api/evaluate/precheck", json={"dataset_id": dataset_id})

    assert response.status_code == 400
    assert response.json()["code"] == 40001

    missing = client.post("/api/evaluate/precheck", json={"dataset_id": "ds_not_exists"})
    assert missing.status_code == 404


# [AI生成] 正常：评估任务跑完并产出指标与图表
def test_evaluate_run_completes(client, evaluate_job_id):
    response = client.get(f"/api/evaluate/results/{evaluate_job_id}")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["sample_count"] == 4
    assert set(data["metrics"]) >= {"accuracy", "precision", "recall", "f1", "auc", "mcc"}
    assert 0 <= data["metrics"]["accuracy"] <= 1
    assert data["figures"]


# [AI生成] 异常/边界：评估参数非法
@pytest.mark.parametrize(
    ("metrics", "threshold", "code"),
    [([], 0.5, 40001), (["not-real"], 0.5, 40001), (["accuracy"], 1.5, 40001)],
    ids=["no_metrics", "unknown_metric", "bad_threshold"],
)
def test_evaluate_run_rejects_bad_params(client, prediction_csv, metrics, threshold, code):
    file_id = client.post(
        "/api/evaluate/import",
        files={"file": ("predictions.csv", prediction_csv, "text/csv")},
    ).json()["data"]["file_id"]

    response = client.post("/api/evaluate/run", json={
        "source": {"kind": "file", "id": file_id},
        "metrics": metrics, "threshold": threshold,
    })

    assert response.status_code == 400
    assert response.json()["code"] == code


# [AI生成] 正常/异常：图表下载
def test_evaluate_figure(client, evaluate_job_id):
    result = client.get(f"/api/evaluate/results/{evaluate_job_id}").json()["data"]
    figure_type = result["figures"][0]["type"]

    good = client.get(f"/api/evaluate/results/{evaluate_job_id}/figures/{figure_type}")
    assert good.status_code == 200
    assert good.content[:8] == b"\x89PNG\r\n\x1a\n"

    bad = client.get(f"/api/evaluate/results/{evaluate_job_id}/figures/not-a-figure")
    assert bad.status_code == 409
    assert bad.json()["code"] == 40901


# [AI生成] 正常/异常：评估指标导出
def test_evaluate_export(client, evaluate_job_id):
    good = client.get(
        f"/api/evaluate/results/{evaluate_job_id}/export",
        params={"filename": "metrics", "format": "csv"},
    )
    assert good.status_code == 200
    assert b"accuracy" in good.content

    bad = client.get(
        f"/api/evaluate/results/{evaluate_job_id}/export",
        params={"filename": "metrics", "format": "exe"},
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 正常/异常：保存评估记录并查历史
def test_evaluate_save_and_history(client, evaluate_job_id):
    saved = client.post("/api/evaluate/save", json={
        "job_id": evaluate_job_id, "name": "集成评估记录",
    })
    assert saved.status_code == 200
    evaluation_id = saved.json()["data"]["evaluation_id"]

    history = client.get("/api/evaluate/history", params={"q": "集成"})
    assert history.status_code == 200
    assert history.json()["data"]["total"] == 1

    detail = client.get(f"/api/evaluate/history/{evaluation_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["name"] == "集成评估记录"

    bad = client.post("/api/evaluate/save", json={
        "job_id": "job_not_exists", "name": "无效记录",
    })
    assert bad.status_code in (404, 409)


# [AI生成] 正常/异常：历史图表与导出
def test_evaluate_history_figure_and_export(client, evaluate_job_id):
    evaluation_id = client.post("/api/evaluate/save", json={
        "job_id": evaluate_job_id, "name": "带图表的记录",
    }).json()["data"]["evaluation_id"]
    figure_type = client.get(
        f"/api/evaluate/results/{evaluate_job_id}"
    ).json()["data"]["figures"][0]["type"]

    figure = client.get(f"/api/evaluate/history/{evaluation_id}/figures/{figure_type}")
    assert figure.status_code == 200
    assert figure.content[:4] == b"\x89PNG"

    exported = client.get(
        f"/api/evaluate/history/{evaluation_id}/export",
        params={"filename": "history", "format": "csv"},
    )
    assert exported.status_code == 200
    assert b"accuracy" in exported.content


# [AI生成] 正常/异常：删除评估记录
def test_evaluate_delete_history(client, evaluate_job_id):
    evaluation_id = client.post("/api/evaluate/save", json={
        "job_id": evaluate_job_id, "name": "待删除记录",
    }).json()["data"]["evaluation_id"]

    assert client.delete(f"/api/evaluate/history/{evaluation_id}").status_code == 200
    assert client.get(f"/api/evaluate/history/{evaluation_id}").status_code == 404


# [AI生成] 异常：不存在/别人的评估结果
def test_evaluate_results_missing_and_isolated(client, other_client, evaluate_job_id):
    missing = client.get("/api/evaluate/results/job_not_exists")
    assert missing.status_code in (404, 409)
    assert missing.json()["code"] != 0

    other = other_client.get(f"/api/evaluate/results/{evaluate_job_id}")
    assert other.status_code == 404
    assert other.json()["code"] == 40401
