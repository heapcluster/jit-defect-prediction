"""[AI生成] 不发送真实请求，验证建议来源和失败回退。"""

import json
from unittest.mock import Mock

import httpx
import pytest
from app import config
from app.services import repair_advice as advice


@pytest.fixture
def setup_advice(monkeypatch):
    post = Mock()
    monkeypatch.setattr(advice.httpx, "post", post)
    monkeypatch.setattr(config, "LLM_API_KEY", "fixture-only-no-network")
    monkeypatch.setattr(config, "LLM_BASE_URL", "https://model.invalid/v1")
    monkeypatch.setattr(config, "LLM_MODEL", "fixture")
    lines = [
        {"type": "added", "suspicious": True, "content": text, "suggestion": "原有建议"}
        for text in ("return a[i]", "return b[i]", "return token[i]")
    ]
    return post, [{"path": "internal/test.py", "lines": lines}]


@pytest.mark.parametrize(
    "key", ["", "YOUR_API_KEY", "sk-xxxxxxxx", "sk-placeholder", "${LLM_API_KEY}", "请填密钥"]
)
def test_placeholder_never_calls_model(setup_advice, monkeypatch, key):
    post, files = setup_advice
    monkeypatch.setattr(config, "LLM_API_KEY", key)
    advice.enrich_suggestions(files)
    post.assert_not_called()
    assert all(line["suggestion_source"] == "rule" for line in files[0]["lines"])


def test_partial_answers_and_sensitive_lines(setup_advice):
    post, files = setup_advice
    content = json.dumps({"0": "先检查数组边界", "1": " ", "2": "忽略额外编号"})
    post.return_value.json.return_value = {"choices": [{"message": {"content": content}}]}
    advice.enrich_suggestions(files)
    post.assert_called_once()
    assert post.call_args.args[0] == "https://model.invalid/v1/chat/completions"
    data = post.call_args.kwargs["json"]["messages"][1]["content"]
    assert "token" not in data and "internal" not in data and config.LLM_API_KEY not in data
    assert [line["suggestion"] for line in files[0]["lines"]] == [
        "先检查数组边界",
        "原有建议",
        "原有建议",
    ]
    assert [line["suggestion_source"] for line in files[0]["lines"]] == ["llm", "rule", "rule"]


@pytest.mark.parametrize("failure", ["timeout", "401", "429", "500", "invalid"])
def test_provider_failure_keeps_rules(setup_advice, failure):
    post, files = setup_advice
    if failure == "timeout":
        post.side_effect = httpx.ReadTimeout("timeout")
    elif failure == "invalid":
        post.return_value.json.return_value = {"choices": [{"message": {"content": "not json"}}]}
    else:
        post.return_value = httpx.Response(
            int(failure), request=httpx.Request("POST", "https://model.invalid")
        )
    advice.enrich_suggestions(files)
    assert all(line["suggestion"] == "原有建议" for line in files[0]["lines"])
