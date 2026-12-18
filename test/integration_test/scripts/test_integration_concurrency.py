# === AI 辅助说明 ===
# 本文件共 2 条测试用例
# [AI生成]：0 条
# [AI生成-人工修改]：0 条
# [手写]：2 条（并发场景由人工补充，AI 生成的用例集没有覆盖）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_chain_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""并发场景：多人同时读配置、同时查任务状态。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from app import db as db_module
from app.models import Job, User
from app.utils import new_id, now


# [手写] 正常/边界：十几个请求同时打进来都正常返回
def test_concurrent_reads(client):
    def read(_index):
        health = client.get("/api/health")
        config = client.get("/api/config")
        return health.status_code, health.json()["code"], config.status_code

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(read, range(12)))

    assert len(results) == 12
    assert all(status == 200 and code == 0 for status, code, _ in results)
    assert all(config_status == 200 for _, _, config_status in results)


# [手写] 正常/边界：同一个任务被并发查询时状态一致
def test_concurrent_job_status(client):
    with db_module.SessionLocal() as session:
        user = session.query(User).filter_by(username="tester").one()
        job = Job(
            job_id=new_id("job"), kind="clean", owner_user_id=user.user_id,
            status="success", params_json="{}", done=1, total=1, created_at=now(),
        )
        session.add(job)
        session.commit()
        job_id = job.job_id

    def read(_index):
        response = client.get(f"/api/jobs/{job_id}")
        return response.status_code, response.json()["data"]["status"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(read, range(8)))

    assert len(results) == 8
    assert all(status == 200 for status, _ in results)
    assert {job_status for _, job_status in results} == {"success"}
