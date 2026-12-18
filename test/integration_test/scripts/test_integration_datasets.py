# === AI 辅助说明 ===
# 本文件共 12 条测试用例
# [AI生成]：11 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工改正空任务号的返回码）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_datasets_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""数据集与存储接口测试。"""
from __future__ import annotations

import pytest


# [AI生成] 正常：登录后能查到数据集列表
def test_datasets_list(client, dataset_id):
    response = client.get("/api/datasets")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] >= 1
    assert data["items"][0]["dataset_id"] == dataset_id
    assert {"name", "line", "sample_count", "source_type"} <= set(data["items"][0])


# [AI生成] 正常/边界：按名称搜索与空结果
def test_datasets_search(client, dataset_id):
    hit = client.get("/api/datasets", params={"q": "集成"})
    assert hit.json()["data"]["total"] == 1

    miss = client.get("/api/datasets", params={"q": "不存在的数据集"})
    assert miss.json()["data"]["total"] == 0
    assert miss.json()["data"]["items"] == []


# [AI生成] 边界：分页参数被限制在合法范围
def test_datasets_pagination_bounds(client, dataset_id):
    response = client.get("/api/datasets", params={"page": 0, "page_size": 999})

    assert response.status_code == 200
    assert response.json()["data"]["page"] == 1
    assert response.json()["data"]["page_size"] <= 100


# [AI生成] 异常：未登录不能查看数据集
def test_datasets_require_login(unauthenticated):
    response = unauthenticated.get("/api/datasets")

    assert response.status_code == 401
    assert response.json()["code"] == 40101


# [AI生成] 正常：数据集详情包含列契约与分页成员
def test_dataset_detail(client, dataset_id):
    response = client.get(f"/api/datasets/{dataset_id}", params={"page": 1, "page_size": 2})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["dataset_id"] == dataset_id
    assert "contains_bug" in data["columns"]
    assert len(data["members"]["items"]) == 2
    assert data["members"]["total"] == 4


# [AI生成] 异常：不存在的数据集返回 404
def test_dataset_detail_missing(client):
    response = client.get("/api/datasets/ds_not_exists")

    assert response.status_code == 404
    assert response.json()["code"] == 40401


# [AI生成] 异常：不能查看别人的数据集
def test_dataset_detail_other_user(client, other_client, dataset_id):
    response = other_client.get(f"/api/datasets/{dataset_id}")

    assert response.status_code == 404
    assert response.json()["code"] == 40401


# [AI生成-人工修改] 正常/异常：保存数据集时的参数校验（人工改正空任务号的返回码）
def test_dataset_save_validation(client):
    empty = client.post("/api/datasets", json={"job_id": "", "name": "新数据集"})
    assert empty.status_code == 404
    assert empty.json()["code"] == 40401

    bad_name = client.post("/api/datasets", json={"job_id": "job_not_exists", "name": "非法/名称"})
    assert bad_name.status_code == 400
    assert bad_name.json()["code"] == 40001

    missing_job = client.post("/api/datasets", json={"job_id": "job_not_exists", "name": "新数据集"})
    assert missing_job.status_code in (404, 409)
    assert missing_job.json()["code"] != 0


# [AI生成] 正常/异常：删除数据集
def test_dataset_delete(client, dataset_id):
    assert client.delete(f"/api/datasets/{dataset_id}").status_code == 200

    response = client.get(f"/api/datasets/{dataset_id}")
    assert response.status_code == 404

    missing = client.delete("/api/datasets/ds_not_exists")
    assert missing.status_code == 404


# [AI生成] 正常/边界：资产列表筛选
def test_storage_files_filters(client, dataset_id):
    response = client.get("/api/storage/files", params={"type": "dataset", "page": 1, "page_size": 10})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] >= 1
    assert all(item["type"] == "dataset" for item in data["items"])

    none = client.get("/api/storage/files", params={"q": "完全不匹配的关键字"})
    assert none.json()["data"]["total"] == 0


# [AI生成] 异常：资产下载参数非法
@pytest.mark.parametrize("asset_id", ["not-exist", ""])
def test_storage_download_rejects_bad_id(client, asset_id):
    response = client.get(f"/api/storage/files/{asset_id}/download")

    assert response.status_code in (400, 404)
    assert response.json().get("code") != 0
