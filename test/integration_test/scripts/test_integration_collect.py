# === AI 辅助说明 ===
# 本文件共 10 条测试用例
# [AI生成]：9 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工补上非法模式的校验）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_collect_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""缺陷采集接口测试：分支、预检、启动任务、结果查询与导出。"""
from __future__ import annotations

import pytest

from app.constants import EXPERT_COLUMNS
from app.services import artifacts, collect

REPO = {"repo_url": "https://github.com/demo/repo", "branch": "main", "mode": "expert"}


@pytest.fixture()
def collect_job_id(client, monkeypatch, expert_csv):
    monkeypatch.setattr(collect, "branch_list", lambda url: ["main", "dev"])
    monkeypatch.setattr(collect, "precheck", lambda *args, **kwargs: {"estimate": "ok"})

    checked = client.post("/api/collect/precheck", json=REPO)
    assert checked.status_code == 200, checked.text

    def fake_run(ctx):
        folder = artifacts.output_dir(ctx.user_id, ctx.job_id)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "commits.csv"
        path.write_bytes(expert_csv)
        ctx.set_output({
            "data_path": artifacts.rel(path),
            "columns": EXPERT_COLUMNS,
            "summary": {"total": 4, "pos": 2, "neg": 2},
        })

    monkeypatch.setattr(collect, "run_collect", fake_run)

    started = client.post("/api/collect/run", json=REPO)
    assert started.status_code == 202, started.text
    return started.json()["data"]["job_id"]


# [AI生成] 正常/异常：分支列表
def test_collect_branches(client, monkeypatch):
    monkeypatch.setattr(collect, "branch_list", lambda url: ["main", "dev"])

    good = client.get("/api/collect/branches", params={"repo_url": REPO["repo_url"]})
    assert good.status_code == 200
    assert good.json()["data"] == ["main", "dev"]

    missing = client.get("/api/collect/branches")
    assert missing.status_code in (400, 422)


# [AI生成-人工修改] 正常/异常：采集预检（人工补了非法模式的校验）
def test_collect_precheck(client, monkeypatch):
    from app.errors import AppError

    def fake_precheck(repo_url, branch, mode, *args, **kwargs):
        if mode not in ("expert", "semantic"):
            raise AppError(40001, "解析方式非法")
        return {"estimate": "fast"}

    monkeypatch.setattr(collect, "precheck", fake_precheck)

    good = client.post("/api/collect/precheck", json=REPO)
    assert good.status_code == 200
    assert good.json()["data"]["estimate"] == "fast"

    bad = client.post("/api/collect/precheck", json={**REPO, "mode": "bad"})
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 异常：没做预检不能启动采集
def test_collect_run_requires_precheck(client, monkeypatch):
    monkeypatch.setattr(collect, "branch_list", lambda url: ["main"])

    response = client.post("/api/collect/run", json=REPO)

    assert response.status_code == 409
    assert response.json()["code"] == 40901


# [AI生成] 异常/边界：采集参数不合法
@pytest.mark.parametrize(
    "payload",
    [{**REPO, "mode": "bad"}, {**REPO, "branch": ""}],
    ids=["bad_mode", "empty_branch"],
)
def test_collect_run_rejects_bad_params(client, payload):
    response = client.post("/api/collect/run", json=payload)

    assert response.status_code == 400
    assert response.json()["code"] == 40001


# [AI生成] 正常：采集任务跑完
def test_collect_run_completes(client, collect_job_id):
    response = client.get(f"/api/jobs/{collect_job_id}")

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "success"
    assert response.json()["data"]["kind"] == "collect"


# [AI生成] 正常/边界：采集结果分页与汇总
def test_collect_rows(client, collect_job_id):
    response = client.get(
        f"/api/collect/results/{collect_job_id}/rows",
        params={"page": 1, "page_size": 2},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] == 4
    assert data["summary"]["pos"] == 2
    assert len(data["items"]) == 2
    assert "commit_hash" in data["columns"]


# [AI生成] 正常/异常：导出 CSV 与 Excel
@pytest.mark.parametrize("fmt", ["csv", "excel"])
def test_collect_export(client, collect_job_id, fmt):
    response = client.get(
        f"/api/collect/results/{collect_job_id}/export",
        params={"filename": "collected", "format": fmt},
    )

    assert response.status_code == 200
    assert response.content

    bad = client.get(
        f"/api/collect/results/{collect_job_id}/export",
        params={"filename": "collected", "format": "exe"},
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001


# [AI生成] 异常：不存在/别人的采集结果
def test_collect_results_missing_and_isolated(client, other_client, collect_job_id):
    missing = client.get("/api/collect/results/job_not_exists/rows")
    assert missing.status_code in (404, 409)
    assert missing.json()["code"] != 0

    other = other_client.get(f"/api/collect/results/{collect_job_id}/rows")
    assert other.status_code == 404
    assert other.json()["code"] == 40401
