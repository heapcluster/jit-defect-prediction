# === AI 辅助说明 ===
# 本文件共 14 条测试用例
# [AI生成]：13 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工把样本量补到训练所需的最小值）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_train_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""训练接口测试：上传、预检、启动任务、查结果、下载产物、保存模型。"""
from __future__ import annotations

import pytest


@pytest.fixture()
def train_job_id(client, train_csv):
    uploaded = client.post(
        "/api/train/import",
        files={"file": ("data.csv", train_csv, "text/csv")},
    )
    assert uploaded.status_code == 200, uploaded.text
    file_id = uploaded.json()["data"]["file_id"]

    started = client.post("/api/train/run", json={
        "source": {"kind": "file", "id": file_id},
        "algorithms": [{"algo": "lr"}],
        "split": {"mode": "time", "ratios": {"train": 70, "valid": 15, "test": 15}},
    })
    assert started.status_code == 202, started.text
    return started.json()["data"]["job_id"]


# [AI生成-人工修改] 正常：上传训练数据返回样本统计
# 人工把样本量加到 20 条，否则验证集只有一条、正负样本不全，训练会被拒。
def test_train_import_ok(client, train_csv):
    response = client.post(
        "/api/train/import",
        files={"file": ("data.csv", train_csv, "text/csv")},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["line"] == "expert"
    assert data["sample_count"] == 20
    assert data["pos"] == 10
    assert data["neg"] == 10


# [AI生成] 异常/边界：训练数据上传失败
def test_train_import_failures(client):
    missing = client.post("/api/train/import", files={})
    assert missing.status_code in (400, 422)

    bad = client.post(
        "/api/train/import",
        files={"file": ("bad.csv", b"a,b,c\n1,2,3\n", "text/csv")},
    )
    assert bad.status_code in (400, 422)
    assert bad.json().get("code") != 0


# [AI生成] 正常/异常：训练预检
def test_train_precheck(client, dataset_id):
    good = client.post("/api/train/precheck", json={"dataset_id": dataset_id})
    assert good.status_code == 200
    data = good.json()["data"]
    assert data["sample_count"] == 4
    assert data["pos"] == 2
    assert any(item["algo"] == "lr" for item in data["algorithms"])

    missing = client.post("/api/train/precheck", json={"dataset_id": "ds_not_exists"})
    assert missing.status_code == 404
    assert missing.json()["code"] == 40401


# [AI生成] 正常：训练任务跑完并给出模型结果
def test_train_run_completes(client, train_job_id):
    result = client.get(f"/api/train/results/{train_job_id}")

    assert result.status_code == 200
    data = result.json()["data"]
    assert data["line"] == "expert"
    assert len(data["models"]) == 1
    assert data["models"][0]["algo"] == "lr"
    assert set(data["split_counts"]) >= {"train", "valid", "test"}


# [AI生成] 异常/边界：算法与切分参数非法
@pytest.mark.parametrize(
    ("algorithms", "split", "code"),
    [
        ([], {"mode": "time", "ratios": {"train": 70, "valid": 15, "test": 15}}, 40001),
        ([{"algo": "not-real"}], {"mode": "time", "ratios": {"train": 70, "valid": 15, "test": 15}}, 40001),
        ([{"algo": "lr"}, {"algo": "lr"}], {"mode": "time", "ratios": {"train": 70, "valid": 15, "test": 15}}, 40001),
        ([{"algo": "lr"}], {"mode": "time", "ratios": {"train": 10, "valid": 10, "test": 10}}, 40001),
    ],
    ids=["no_algorithm", "unknown_algorithm", "duplicate_algorithm", "bad_split"],
)
def test_train_run_rejects_bad_params(client, algorithms, split, code):
    response = client.post("/api/train/run", json={
        "source": {"kind": "file", "id": "not-exist"},
        "algorithms": algorithms,
        "split": split,
    })

    assert response.status_code == 400
    assert response.json()["code"] == code


# [AI生成] 正常/边界：训练结果分页与不存在任务
def test_train_result_missing_job(client):
    response = client.get("/api/train/results/job_not_exists")

    assert response.status_code in (404, 409)
    assert response.json()["code"] != 0


# [AI生成] 正常：下载训练产物
def test_train_output_download(client, train_job_id):
    result = client.get(f"/api/train/results/{train_job_id}").json()["data"]
    model_name = result["models"][0]["model_name"]

    response = client.get(f"/api/train/outputs/{train_job_id}/{model_name}")

    assert response.status_code == 200
    assert response.content


# [AI生成] 异常：下载不存在的产物
def test_train_output_missing(client, train_job_id):
    response = client.get(f"/api/train/outputs/{train_job_id}/not-a-model")

    assert response.status_code == 404
    assert response.json()["code"] == 40401


# [AI生成] 正常/异常：导出测试集
def test_train_export_test_set(client, train_job_id):
    good = client.get(
        f"/api/train/results/{train_job_id}/test-set/export",
        params={"filename": "test-set", "format": "csv"},
    )
    assert good.status_code == 200
    assert b"contains_bug" in good.content

    bad = client.get(
        f"/api/train/results/{train_job_id}/test-set/export",
        params={"filename": "test-set", "format": "exe"},
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 正常/异常：保存模型与测试集
def test_train_save_model(client, train_job_id):
    result = client.get(f"/api/train/results/{train_job_id}").json()["data"]
    model_name = result["models"][0]["model_name"]

    saved = client.post("/api/train/save", json={
        "job_id": train_job_id, "model_names": [model_name],
        "save_test": False,
    })

    assert saved.status_code == 200
    assert saved.json()["data"]["saved_models"] == [model_name]

    invalid = client.post("/api/train/save", json={
        "job_id": train_job_id, "model_names": [], "save_test": False,
    })
    assert invalid.status_code == 400
    assert invalid.json()["code"] == 40001


# [AI生成] 异常：不能读别人的训练结果
def test_train_result_isolated_by_user(client, other_client, train_job_id):
    response = other_client.get(f"/api/train/results/{train_job_id}")

    assert response.status_code in (404, 409)
    assert response.json()["code"] != 0
