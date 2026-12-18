# === AI 辅助说明 ===
# 本文件共 13 条测试用例
# [AI生成]：11 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工按真实响应结构改正断言）
# [手写]：1 条（删除模型接口，人工补的用例）
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_system_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""系统、登录、配置、页面进度、算法与任务接口测试。"""
from __future__ import annotations

from app import db as db_module
from app.models import Job, Model, User
from app.utils import new_id, now


# [AI生成] 正常：健康检查返回统一信封
def test_health_ok(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "ok"


# [AI生成] 正常/边界：登录成功与失败
def test_login_success_and_failures(client):
    good = client.post("/api/auth/login", json={"username": "tester", "password": "pass123"})
    assert good.status_code == 200
    assert good.json()["data"]["user"]["username"] == "tester"

    wrong = client.post("/api/auth/login", json={"username": "tester", "password": "wrong"})
    assert wrong.status_code == 401
    assert wrong.json()["code"] == 40101

    missing = client.post("/api/auth/login", json={"username": "tester"})
    assert missing.status_code == 400
    assert missing.json()["code"] == 40001


# [AI生成] 正常/异常：退出后会话失效
def test_logout_invalidates_session(client):
    assert client.post("/api/auth/logout").status_code == 200

    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == 40101


# [AI生成] 正常：登录后能读到当前用户与统计
def test_auth_me_returns_user_and_counts(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["username"] == "tester"
    assert set(data["counts"]) >= {"datasets", "models"}


# [AI生成] 异常：未登录访问受保护接口
def test_protected_endpoint_requires_login(unauthenticated):
    response = unauthenticated.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["code"] == 40101


# [AI生成] 正常/边界：配置读取与写入
def test_config_read_and_write(client):
    initial = client.get("/api/config")

    assert initial.status_code == 200
    assert isinstance(initial.json()["data"]["items"], dict)

    saved = client.put("/api/config", json={"items": {"estimate_warn_minutes": 5}})
    assert saved.status_code == 200
    assert saved.json()["data"]["items"]["estimate_warn_minutes"] == 5

    after = client.get("/api/config")
    assert after.json()["data"]["items"]["estimate_warn_minutes"] == 5


# [AI生成] 异常/边界：配置参数非法
def test_config_rejects_invalid_items(client):
    unknown = client.put("/api/config", json={"items": {"not_a_key": 3}})
    assert unknown.status_code == 400
    assert unknown.json()["code"] == 40001

    negative = client.put("/api/config", json={"items": {"estimate_warn_minutes": 0}})
    assert negative.status_code == 400
    assert negative.json()["code"] == 40001

    empty = client.put("/api/config", json={})
    assert empty.status_code == 200
    assert empty.json()["data"]["items"] == {}


# [AI生成-人工修改] 正常/边界/异常：页面进度读写与重置（人工按真实响应改正断言）
def test_page_state_round_trip(client):
    empty = client.get("/api/page-state/predict")
    assert empty.status_code == 200
    assert empty.json()["data"] is None

    saved = client.put("/api/page-state/predict", json={"step": 2, "done": True})
    assert saved.status_code == 200
    assert saved.json()["data"]["updated_at"]

    loaded = client.get("/api/page-state/predict")
    assert loaded.json()["data"]["state"]["step"] == 2
    assert loaded.json()["data"]["state"]["done"] is True

    assert client.delete("/api/page-state/predict").status_code == 200
    assert client.get("/api/page-state/predict").json()["data"] is None


# [AI生成] 边界：非法页面名返回契约错误
def test_page_state_rejects_unknown_page(client):
    response = client.put("/api/page-state/not-a-page", json={"step": 1})

    assert response.status_code in (400, 404)
    assert response.json()["code"] != 0


# [AI生成] 正常/边界：算法清单与筛选
def test_algorithms_list_and_filter(client):
    response = client.get("/api/algorithms")

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert len(items) >= 10
    assert {"algo", "line", "family", "defaults"} <= set(items[0])

    expert = client.get("/api/algorithms", params={"line": "expert"})
    assert all(item["line"] == "expert" for item in expert.json()["data"]["items"])

    none = client.get("/api/algorithms", params={"q": "no-such-algorithm"})
    assert none.json()["data"]["items"] == []


# [AI生成] 正常/异常：资产列表与不存在的文件
def test_storage_files_and_missing_download(client):
    response = client.get("/api/storage/files")

    assert response.status_code == 200
    assert isinstance(response.json()["data"]["items"], list)

    missing = client.get("/api/storage/files/not-exist/download")
    assert missing.status_code in (400, 404)
    assert missing.json()["code"] != 0


# [AI生成] 正常/异常：任务状态与取消
def test_job_status_and_cancel(client):
    with db_module.SessionLocal() as session:
        user = session.query(User).filter_by(username="tester").one()
        job = Job(
            job_id=new_id("job"), kind="clean", owner_user_id=user.user_id,
            status="queued", params_json="{}", done=0, total=1, created_at=now(),
        )
        session.add(job)
        session.commit()
        job_id = job.job_id

    status = client.get(f"/api/jobs/{job_id}")
    assert status.status_code == 200
    assert status.json()["data"]["job_id"] == job_id

    cancelled = client.post(f"/api/jobs/{job_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["status"] == "cancelled"

    missing = client.get("/api/jobs/job_not_exists")
    assert missing.status_code == 404
    assert missing.json()["code"] == 40401


# [手写] 正常/异常：删除模型，以及删除不存在的模型
def test_delete_model(client):
    with db_module.SessionLocal() as session:
        user = session.query(User).filter_by(username="tester").one()
        session.add(Model(
            model_name="demo-model", owner_user_id=user.user_id,
            line="expert", algo="lr", trained_at=now(),
        ))
        session.commit()

    assert client.delete("/api/models/demo-model").status_code == 200

    missing = client.delete("/api/models/demo-model")
    assert missing.status_code == 404
    assert missing.json()["code"] == 40401
