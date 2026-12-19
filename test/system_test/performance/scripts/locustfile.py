"""Read-only load test for the isolated JIT system test environment."""

import os

from locust import HttpUser, between, task
from locust.exception import StopUser


class AssessmentReader(HttpUser):
    wait_time = between(0.3, 0.7)

    def on_start(self):
        if self.host.rstrip("/") != "http://127.0.0.1:15173":
            raise StopUser("Run against the isolated local test service.")
        credentials = {
            "username": os.environ["JIT_LOAD_USERNAME"],
            "password": os.environ["JIT_LOAD_PASSWORD"],
        }
        self.prediction_job = os.environ["JIT_LOAD_PREDICTION_JOB"]
        response = self.client.post("/api/auth/login", name="会话准备", json=credentials)
        if response.status_code != 200 or response.json().get("code") != 0:
            raise StopUser("Test login was rejected.")

    def on_stop(self):
        if self.client.cookies:
            self.client.post("/api/auth/logout", name="会话清理")

    def verify(self, route, name, count=0):
        with self.client.get(route, name=name, catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
                return
            payload = response.json()
            total = (payload.get("data") or {}).get("total", 0)
            if payload.get("code") != 0 or total < count:
                response.failure(f"Invalid result: code={payload.get('code')}, total={total}")

    @task(1)
    def list_datasets(self):
        self.verify("/api/datasets", "数据集列表", count=1)

    @task(1)
    def list_prediction_rows(self):
        self.verify(
            f"/api/predict/results/{self.prediction_job}/rows?page=1&page_size=20",
            "预测结果分页",
            count=60,
        )

    @task(1)
    def evaluation_history(self):
        self.verify("/api/evaluate/history", "评估历史", count=1)
