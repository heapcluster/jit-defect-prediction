# === AI 辅助说明 ===
# 本文件共 13 条测试用例
# [AI生成]：10 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：2 条（人工改正异步任务的失败断言）
# [手写]：1 条（导出文件名带中文的边界，人工补的用例）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_clean_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""数据清洗接口测试：上传、启动任务、查步骤、查结果、导出。"""
from __future__ import annotations

import pytest


@pytest.fixture()
def clean_job_id(client, expert_csv):
    uploaded = client.post(
        "/api/clean/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    )
    assert uploaded.status_code == 200, uploaded.text
    file_id = uploaded.json()["data"]["file_id"]

    started = client.post("/api/clean/run", json={
        "source": {"kind": "file", "id": file_id},
        "operations": [{"op": "label", "params": {}}],
    })
    assert started.status_code == 202, started.text
    return started.json()["data"]["job_id"]


# [AI生成] 正常：上传 CSV 返回列契约与预览
def test_clean_import_ok(client, expert_csv):
    response = client.post(
        "/api/clean/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["line"] == "expert"
    assert data["row_count"] == 4
    assert "contains_bug" in data["columns"]
    assert len(data["preview"]) <= 10


# [AI生成] 异常/边界：上传缺文件与非法表头
def test_clean_import_failures(client):
    missing = client.post("/api/clean/import", files={})
    assert missing.status_code in (400, 422)

    bad = client.post(
        "/api/clean/import",
        files={"file": ("bad.csv", b"a,b,c\n1,2,3\n", "text/csv")},
    )
    assert bad.status_code in (400, 422)
    assert bad.json().get("code") != 0


# [AI生成] 异常：未登录不能上传
def test_clean_import_requires_login(unauthenticated, expert_csv):
    response = unauthenticated.post(
        "/api/clean/import",
        files={"file": ("data.csv", expert_csv, "text/csv")},
    )

    assert response.status_code == 401


# [AI生成] 正常：启动清洗任务并等到成功
def test_clean_run_completes(client, clean_job_id):
    response = client.get(f"/api/jobs/{clean_job_id}")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "success"
    assert data["kind"] == "clean"


# [AI生成] 异常/边界：清洗参数不合法
# [AI生成] 异常/边界：清洗参数不合法
def test_clean_run_rejects_empty_operations(client):
    response = client.post("/api/clean/run", json={
        "source": {"kind": "file", "id": "x"}, "operations": [],
    })

    assert response.status_code == 400
    assert response.json()["code"] == 40001


# [AI生成-人工修改] 异常/边界：数据源非法时任务受理后失败
# 人工核对：接口先受理再在后台失败，不能按同步 400 来断言。
@pytest.mark.parametrize(
    "source",
    [{"kind": "bad", "id": "x"}, {"kind": "file", "id": ""}],
    ids=["bad_source_kind", "empty_source_id"],
)
def test_clean_run_fails_on_bad_source(client, source):
    started = client.post("/api/clean/run", json={
        "source": source, "operations": [{"op": "label"}],
    })

    assert started.status_code == 202
    job_id = started.json()["data"]["job_id"]
    status = client.get(f"/api/jobs/{job_id}")
    assert status.json()["data"]["status"] == "failed"
    assert status.json()["data"]["error_message"]


# [AI生成] 正常：清洗步骤记录
def test_clean_steps(client, clean_job_id):
    response = client.get(f"/api/clean/results/{clean_job_id}/steps")

    assert response.status_code == 200
    steps = response.json()["data"]["steps"]
    assert len(steps) == 1
    assert steps[0]["op"] == "label"
    assert steps[0]["after"] == 4


# [AI生成] 正常/边界：清洗结果分页
def test_clean_rows(client, clean_job_id):
    response = client.get(f"/api/clean/results/{clean_job_id}/rows", params={"page": 1, "page_size": 2})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] == 4
    assert len(data["items"]) == 2
    assert "risk_score" not in data["items"][0]


# [AI生成] 正常/异常：导出 CSV 与非法格式
def test_clean_export(client, clean_job_id):
    good = client.get(
        f"/api/clean/results/{clean_job_id}/export",
        params={"filename": "cleaned", "format": "csv"},
    )
    assert good.status_code == 200
    assert "csv" in good.headers["content-type"]

    bad = client.get(
        f"/api/clean/results/{clean_job_id}/export",
        params={"filename": "cleaned", "format": "exe"},
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 异常：不存在的任务不能查结果
def test_clean_results_missing_job(client):
    for suffix in ("steps", "rows"):
        response = client.get(f"/api/clean/results/job_not_exists/{suffix}")
        assert response.status_code in (404, 409)
        assert response.json()["code"] != 0


# [AI生成] 异常：不能看别人的清洗结果
def test_clean_results_isolated_by_user(client, other_client, clean_job_id):
    response = other_client.get(f"/api/clean/results/{clean_job_id}/rows")

    assert response.status_code in (404, 409)
    assert response.json()["code"] != 0


# [手写] 边界输入：导出文件名带中文和空格时仍能正常下载
def test_clean_export_with_special_filename(client, clean_job_id):
    response = client.get(
        f"/api/clean/results/{clean_job_id}/export",
        params={"filename": "清洗 结果测试", "format": "csv"},
    )

    assert response.status_code == 200
    assert response.content
