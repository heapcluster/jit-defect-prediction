# === AI 辅助说明 ===
# 本文件共 19 条测试用例
# [AI生成]：15 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：3 条（人工改正返回码，并核对前置条件不足时的报错）
# [手写]：1 条（阈值取两端值时标签应全正或全负，人工补的边界用例）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_predict_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""预测接口测试：上传数据与模型、预检、推理、结果查询与业务断言。"""
from __future__ import annotations

import pytest


@pytest.fixture()
def predict_job_id(client, expert_csv, model_bytes):
    uploaded = client.post(
        "/api/predict/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    )
    assert uploaded.status_code == 200, uploaded.text
    file_id = uploaded.json()["data"]["file_id"]

    model = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "expert"},
    )
    assert model.status_code == 200, model.text
    model_ref = model.json()["data"]["model_ref"]

    started = client.post("/api/predict/run", json={
        "source": {"kind": "file", "id": file_id},
        "model": {"kind": "uploaded", "model_ref": model_ref},
        "threshold": 0.5,
    })
    assert started.status_code == 202, started.text
    return started.json()["data"]["job_id"]


# [AI生成] 正常：上传待预测数据（允许没有标签）
def test_predict_import_ok(client, expert_csv):
    response = client.post(
        "/api/predict/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["line"] == "expert"
    assert data["has_label"] is True
    assert data["sample_count"] == 4
    assert "risk_score" not in data["columns"]


# [AI生成] 异常/边界：上传预测数据失败
def test_predict_import_failures(client):
    missing = client.post("/api/predict/import", files={})
    assert missing.status_code in (400, 422)

    bad = client.post(
        "/api/predict/import",
        files={"file": ("bad.csv", b"a,b,c\n1,2,3\n", "text/csv")},
    )
    assert bad.status_code in (400, 422)
    assert bad.json().get("code") != 0


# [AI生成] 正常/异常：预测预检
def test_predict_precheck(client, dataset_id):
    good = client.post("/api/predict/precheck", json={"dataset_id": dataset_id})
    assert good.status_code == 200
    assert good.json()["data"]["line"] == "expert"

    missing = client.post("/api/predict/precheck", json={"dataset_id": "ds_not_exists"})
    assert missing.status_code == 404
    assert missing.json()["code"] == 40401


# [AI生成] 正常/异常：上传模型与模型线
def test_predict_import_model(client, model_bytes):
    good = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "expert"},
    )
    assert good.status_code == 200
    data = good.json()["data"]
    assert data["line"] == "expert"
    assert data["framework"] == "sklearn"
    assert data["n_features"] == 14

    bad = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "no-such-line"},
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 异常：上传的模型文件不是模型
def test_predict_import_model_corrupt(client):
    response = client.post(
        "/api/predict/import-model",
        files={"file": ("bad.pkl", b"not a model", "application/octet-stream")},
        data={"line": "expert"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == 42201


# [AI生成] 正常/异常：保存导入的模型
def test_predict_save_model(client, model_bytes):
    uploaded = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "expert"},
    ).json()["data"]

    saved = client.post("/api/predict/save-model", json={
        "model_ref": uploaded["model_ref"], "name": "集成测试模型",
    })
    assert saved.status_code == 200
    assert saved.json()["data"]["model_name"]

    missing = client.post("/api/predict/save-model", json={
        "model_ref": "not-exist", "name": "模型",
    })
    assert missing.status_code in (400, 404)


# [AI生成] 正常：预测任务跑完
def test_predict_run_completes(client, predict_job_id):
    response = client.get(f"/api/jobs/{predict_job_id}")

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "success"


# [AI生成-人工修改] 异常/边界：预测参数非法（人工改正非数字阈值的返回码）
@pytest.mark.parametrize(
    ("threshold", "expected"),
    [(-0.1, 400), (1.2, 400), ("bad", 400)],
    ids=["negative_threshold", "over_one", "not_a_number"],
)
def test_predict_run_rejects_bad_threshold(client, expert_csv, model_bytes, threshold, expected):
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
        "model": {"kind": "uploaded", "model_ref": model_ref},
        "threshold": threshold,
    })

    assert response.status_code == expected
    assert response.json().get("code") != 0


# [AI生成] 正常：预测结果的行结构、分数范围与阈值判定
def test_predict_rows_core_assertions(client, predict_job_id):
    response = client.get(f"/api/predict/results/{predict_job_id}/rows")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] == 4
    assert set(data["items"][0]) == {
        "commit_hash", "commit_message", "author_name", "author_date",
        "contains_bug", "risk_score", "predicted_label",
    }
    for row in data["items"]:
        assert 0 <= row["risk_score"] <= 1
        assert row["predicted_label"] in (0, 1)
        assert row["predicted_label"] == int(row["risk_score"] >= 0.5)


# [AI生成] 正常/边界：按预测结果筛选与分页
def test_predict_rows_filter_and_pagination(client, predict_job_id):
    all_rows = client.get(f"/api/predict/results/{predict_job_id}/rows").json()["data"]
    defect = client.get(
        f"/api/predict/results/{predict_job_id}/rows",
        params={"result": "defect", "page": 1, "page_size": 2},
    ).json()["data"]
    normal = client.get(
        f"/api/predict/results/{predict_job_id}/rows",
        params={"result": "normal"},
    ).json()["data"]

    assert defect["total"] + normal["total"] == all_rows["total"]
    assert len(defect["items"]) <= 2

    bad = client.get(f"/api/predict/results/{predict_job_id}/rows", params={"result": "bad"})
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 正常/异常：导出预测结果
def test_predict_export(client, predict_job_id):
    good = client.get(
        f"/api/predict/results/{predict_job_id}/export",
        params={"filename": "predictions", "format": "csv"},
    )
    assert good.status_code == 200
    assert b"risk_score" in good.content

    bad = client.get(
        f"/api/predict/results/{predict_job_id}/export",
        params={"filename": "predictions", "format": "exe"},
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 正常/异常：保存预测结果为数据集
def test_predict_save(client, predict_job_id):
    saved = client.post("/api/predict/save", json={
        "job_id": predict_job_id, "name": "预测结果集",
    })
    assert saved.status_code == 200
    dataset_id = saved.json()["data"]["dataset_id"]

    detail = client.get(f"/api/datasets/{dataset_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["source_type"] == "prediction"

    bad = client.post("/api/predict/save", json={
        "job_id": "job_not_exists", "name": "预测结果集",
    })
    assert bad.status_code in (404, 409)


# [AI生成] 正常/异常：单提交预测详情
def test_predict_commit_detail(client, predict_job_id):
    rows = client.get(f"/api/predict/results/{predict_job_id}/rows").json()["data"]["items"]
    commit_hash = rows[0]["commit_hash"]

    detail = client.get(f"/api/predict/results/{predict_job_id}/commits/{commit_hash}")
    assert detail.status_code == 200
    data = detail.json()["data"]
    assert data["commit_hash"] == commit_hash
    assert data["threshold"] == 0.5
    assert 0 <= data["risk_score"] <= 1

    missing = client.get(f"/api/predict/results/{predict_job_id}/commits/{'f' * 40}")
    assert missing.status_code == 404
    assert missing.json()["code"] == 40401


# [AI生成] 异常：不能查别人的预测结果
def test_predict_results_isolated_by_user(client, other_client, predict_job_id):
    response = other_client.get(f"/api/predict/results/{predict_job_id}/rows")

    assert response.status_code in (404, 409)
    assert response.json()["code"] != 0


# [AI生成-人工修改] 正常/异常：模型解释接口
# 人工核对：没有代码仓库时解释功能按前置条件不足返回 409，属于正确契约。
def test_predict_explain(client, predict_job_id):
    commit_hash = client.get(
        f"/api/predict/results/{predict_job_id}/rows"
    ).json()["data"]["items"][0]["commit_hash"]

    unavailable = client.post("/api/predict/explain", json={
        "job_id": predict_job_id, "commit_hash": commit_hash, "technique": "permutation",
    })
    assert unavailable.status_code == 409
    assert unavailable.json()["code"] != 0

    bad = client.post("/api/predict/explain", json={
        "job_id": predict_job_id, "commit_hash": commit_hash, "technique": "not-real",
    })
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成-人工修改] 正常/异常：缺陷定位接口（人工核对前置条件不足时的 409 契约）
def test_predict_localize(client, predict_job_id):
    commit_hash = client.get(
        f"/api/predict/results/{predict_job_id}/rows"
    ).json()["data"]["items"][0]["commit_hash"]

    unavailable = client.post("/api/predict/localize", json={
        "job_id": predict_job_id, "commit_hash": commit_hash,
    })
    assert unavailable.status_code == 409
    assert unavailable.json()["code"] != 0

    bad = client.post("/api/predict/localize", json={
        "job_id": predict_job_id, "commit_hash": "f" * 40,
    })
    assert bad.status_code == 409
    assert bad.json()["code"] != 0


# [手写] 边界输入：阈值取 0 和 1 时标签必须全为正例和全为负例
def test_predict_threshold_extremes(client, expert_csv, model_bytes):
    file_id = client.post(
        "/api/predict/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    ).json()["data"]["file_id"]
    model_ref = client.post(
        "/api/predict/import-model",
        files={"file": ("model.pkl", model_bytes, "application/octet-stream")},
        data={"line": "expert"},
    ).json()["data"]["model_ref"]

    for threshold, expected in ((0.0, 1), (1.0, 0)):
        started = client.post("/api/predict/run", json={
            "source": {"kind": "file", "id": file_id},
            "model": {"kind": "uploaded", "model_ref": model_ref},
            "threshold": threshold,
        })
        assert started.status_code == 202
        job_id = started.json()["data"]["job_id"]
        rows = client.get(f"/api/predict/results/{job_id}/rows").json()["data"]["items"]
        assert len(rows) == 4
        assert all(row["predicted_label"] == expected for row in rows)
