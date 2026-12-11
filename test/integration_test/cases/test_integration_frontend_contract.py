# === AI 辅助说明 ===
# 本文件共 62 条测试用例（前端接口路径增加后参数化展开）
# [AI生成]：61 条（AI 写的骨架，人工核对后原样保留）
# [AI生成-人工修改]：1 条（人工修好了路由集合的取法）
# [手写]：0 条
# 使用工具：CodeBuddy（Claude Opus 6）
# 提示词见：../prompts/integration_contract_01.md
# 人工审核：2026-12-04 逐条核对，记录见 ../review_record.md
"""前后端联调：前端调用的接口路径与后端路由、响应契约逐项对齐。"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.api import (
    auth, clean, collect, datasets, evaluate, health,
    jobs, page_state, predict, storage, train,
)

ROOT = Path(__file__).resolve().parents[3]
API_DIR = ROOT / "frontend" / "src" / "api"
FRONTEND_SRC = ROOT / "frontend" / "src"
MODULES = (auth, clean, collect, datasets, evaluate, health,
           jobs, page_state, predict, storage, train)
BACKEND_PATHS = {
    "/api" + route.path
    for module in MODULES
    for route in module.router.routes
}


def _frontend_paths():
    found = set()
    pattern = re.compile(r"http\.(?:get|post|put|delete)\(\s*[`']([^`']+)[`']")
    for source in sorted(API_DIR.glob("*.js")):
        for raw in pattern.findall(source.read_text(encoding="utf-8")):
            found.add("/api" + raw.split("?")[0])
    return sorted(found)


def _matches(frontend_path: str, backend_path: str) -> bool:
    left = frontend_path.strip("/").split("/")
    right = backend_path.strip("/").split("/")
    return len(left) == len(right) and all(
        a == b or b.startswith("{") for a, b in zip(left, right)
    )


# [AI生成] 前端调用的每个接口路径都能在后端找到
@pytest.mark.parametrize("path", _frontend_paths(), ids=lambda value: value.replace("/", "_"))
def test_frontend_path_has_backend_route(path):
    assert any(_matches(path, backend) for backend in BACKEND_PATHS), (path, len(BACKEND_PATHS))


# [AI生成-人工修改] 后端实际端点都被前端用到（人工修好了路由集合的取法）
# 这套 FastAPI 的 app.routes 是懒加载的，得从各模块的路由对象里取。
def test_backend_routes_are_covered_by_frontend():
    frontend = _frontend_paths()
    extra = {"/api/health"}
    unused = [backend for backend in BACKEND_PATHS
              if backend not in extra and not any(_matches(path, backend) for path in frontend)]
    assert unused == []


# [AI生成] 响应信封：前端按 code=0 解包 data，后端必须照此返回
def test_success_envelope_matches_frontend(client):
    health = client.get("/api/health").json()
    assert health["code"] == 0
    assert "data" in health

    login = client.post("/api/auth/login", json={
        "username": "tester", "password": "pass123",
    }).json()
    assert login["code"] == 0
    assert login["data"]["user"]["username"] == "tester"


# [AI生成] 错误信封：前端读 code 和 message，后端必须带上
def test_error_envelope_matches_frontend(client):
    response = client.post("/api/auth/login", json={
        "username": "tester", "password": "wrong",
    }).json()

    assert response["code"] != 0
    assert response["message"]


# [AI生成] 登录失效契约：前端把 401 映射成固定错误码
def test_unauthorized_contract(client):
    assert client.post("/api/auth/logout").status_code == 200
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["code"] == 40101


# [AI生成] 前端代码里确实依赖这些业务字段
def test_frontend_expects_core_business_fields():
    sources = "\n".join(
        path.read_text(encoding="utf-8")
        for path in FRONTEND_SRC.rglob("*") if path.suffix in (".js", ".vue")
    )

    assert "code === 0" in sources
    for field in ("risk_score", "predicted_label", "threshold", "items"):
        assert field in sources
