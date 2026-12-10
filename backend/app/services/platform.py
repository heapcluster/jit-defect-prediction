"""GitHub / Gitee 公开接口：分支、缺陷 issue 与分级平台错误。"""

from __future__ import annotations

import copy
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from app import config

_CACHE_TTL_SECONDS = 600
_CACHE: dict[str, tuple[float, object]] = {}

# 各仓库对缺陷 issue 的标签命名不统一，按顺序取第一个有结果的。
GITHUB_BUG_LABELS = ("bug", "type: bug", "type/bug", "defect", "type=defect", ">bug")


def _cached(key: str, loader):
    now = time.time()
    hit = _CACHE.get(key)
    if hit is not None and now - hit[0] < _CACHE_TTL_SECONDS:
        return copy.deepcopy(hit[1])
    value = loader()
    _CACHE[key] = (now, copy.deepcopy(value))
    return value


class PlatformError(RuntimeError):
    def __init__(self, reason: str, detail: str, retry_after_seconds: int | None = None) -> None:
        self.reason = reason
        self.detail = detail
        self.retry_after_seconds = retry_after_seconds
        messages = {
            "rate_limited": "平台接口限流，请稍后重试",
            "network_unavailable": "无法连接代码托管平台，请检查网络或代理后重试",
            "platform_unavailable": "平台服务暂时不可用，请稍后重试",
        }
        super().__init__(messages.get(reason, "平台服务暂时不可用，请稍后重试"))

    def data(self) -> dict:
        return {
            "reason": self.reason,
            "detail": self.detail,
            "retry_after_seconds": self.retry_after_seconds,
        }


def _retry_after(exc: urllib.error.HTTPError) -> int | None:
    headers = exc.headers or {}
    retry = headers.get("Retry-After")
    if retry and str(retry).isdigit():
        return int(retry)
    reset = headers.get("X-RateLimit-Reset")
    if reset and str(reset).isdigit() and headers.get("X-RateLimit-Remaining") == "0":
        return max(0, int(reset) - int(time.time()))
    return None


def _get(url: str, token: str = "") -> tuple[int, object]:
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "jit-defect-prediction"})
    if token:
        if "gitee.com" in url:
            request.add_header("Authorization", f"token {token}")
        else:
            request.add_header("Authorization", f"Bearer {token}")
    last_exc = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return 404, None
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="replace")[:200]
            except Exception:
                pass
            headers = exc.headers or {}
            rate_limited = (
                exc.code == 429
                or headers.get("X-RateLimit-Remaining") == "0"
                or "rate limit" in body.lower()
            )
            if exc.code in (403, 429) and rate_limited:
                raise PlatformError("rate_limited", f"HTTP {exc.code}: rate limit exceeded", _retry_after(exc)) from exc
            raise PlatformError("platform_unavailable", f"HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, http.client.IncompleteRead, ConnectionError) as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(1 + attempt)
    reason = getattr(last_exc, "reason", last_exc)
    raise PlatformError("network_unavailable", str(reason)[:200]) from last_exc


def _paged(url: str, token: str, limit: int | None = None) -> list[dict]:
    items: list[dict] = []
    page = 1
    # GitHub 响应过大时会被网络截断（IncompleteRead），故每页取小一些。
    per_page = 30 if "api.github.com" in url else 100
    while True:
        separator = "&" if "?" in url else "?"
        status, data = _get(f"{url}{separator}per_page={per_page}&page={page}", token)
        if status == 404:
            raise LookupError("仓库不存在或非公开")
        batch = data or []
        if not isinstance(batch, list):
            break
        items.extend(batch)
        if len(batch) < per_page or (limit is not None and len(items) >= limit):
            break
        page += 1
    return items[:limit] if limit is not None else items


def branches(info: dict) -> tuple[str, list[str]]:
    return _cached(f"branches:{info['platform']}:{info['owner']}/{info['repo']}", lambda: _branches_live(info))


def _branches_live(info: dict) -> tuple[str, list[str]]:
    owner, repo = info["owner"], info["repo"]
    if info["platform"] == "github":
        token = config.GITHUB_TOKEN
        status, repo_data = _get(f"https://api.github.com/repos/{owner}/{repo}", token)
        if status == 404:
            raise LookupError("仓库不存在或非公开")
        default = (repo_data or {}).get("default_branch", "main")
        data = _paged(f"https://api.github.com/repos/{owner}/{repo}/branches", token)
        names = [item["name"] for item in data]
        return default, sorted(set(names) | {default})
    token = config.GITEE_TOKEN
    status, repo_data = _get(f"https://gitee.com/api/v5/repos/{owner}/{repo}", token)
    if status == 404:
        raise LookupError("仓库不存在或非公开")
    default = (repo_data or {}).get("default_branch") or "master"
    data = _paged(f"https://gitee.com/api/v5/repos/{owner}/{repo}/branches", token)
    names = [item["name"] for item in data]
    return default, sorted(set(names) | {default})


def _is_gitee_bug(item: dict) -> bool:
    raw = str(item.get("issue_type") or item.get("issue_type_detail") or "").strip().lower()
    normalized = raw.replace("（", "(").replace("）", ")")
    if "缺陷" in normalized or re.search(r"\bbug\b", normalized):
        return True
    for label in item.get("labels") or []:
        name = str(label.get("name") or "").strip().lower()
        if "缺陷" in name or re.search(r"\bbug\b", name):
            return True
    return False


def bug_issues(info: dict, limit: int | None = None) -> list[dict]:
    """返回缺陷 issue 列表：[{number, title, fix_hashes[]}]。"""
    return _cached(
        f"issues:{info['platform']}:{info['owner']}/{info['repo']}:{limit}",
        lambda: _bug_issues_live(info, limit),
    )


def _bug_issues_live(info: dict, limit: int | None = None) -> list[dict]:
    owner, repo = info["owner"], info["repo"]
    if info["platform"] == "github":
        for label in GITHUB_BUG_LABELS:
            url = (
                f"https://api.github.com/repos/{owner}/{repo}/issues"
                f"?state=all&labels={urllib.parse.quote(label, safe='')}"
            )
            data = _paged(url, config.GITHUB_TOKEN, limit)
            issues = []
            for item in data:
                if "pull_request" in item:
                    continue
                issues.append({"number": str(item["number"]), "title": item.get("title", ""), "created_at": item.get("created_at"), "fix_hashes": []})
            if issues:
                return issues
        return []
    url = f"https://gitee.com/api/v5/repos/{owner}/{repo}/issues?state=all"
    data = _paged(url, config.GITEE_TOKEN, limit)
    issues = []
    for item in data:
        if not _is_gitee_bug(item):
            continue
        issues.append({"number": str(item["number"]), "title": item.get("title", ""), "created_at": item.get("created_at"), "fix_hashes": []})
    return issues


def fill_fix_hashes(info: dict, issues: list[dict], commit_hashes: list[str], message_by_hash: dict[str, str]) -> int:
    """用 issue 事件与提交说明两路结果补充修复提交，返回关联成功的 issue 数。"""
    by_number = {str(item["number"]): item for item in issues}
    if info["platform"] == "github":
        pattern = re.compile(r"(?:fix|fixes|fixed|close|closes|closed|resolve|resolves|resolved)\s+#(\d+)", re.IGNORECASE)
    else:
        pattern = re.compile(r"(?:fix|fixes|fixed|close|closes|closed|resolve|resolves|resolved)\s+#([A-Za-z0-9]+)", re.IGNORECASE)
    for commit_hash, message in message_by_hash.items():
        for number in pattern.findall(message or ""):
            item = by_number.get(number)
            if item is not None and commit_hash not in item["fix_hashes"]:
                item["fix_hashes"].append(commit_hash)

    token = config.GITHUB_TOKEN if info["platform"] == "github" else config.GITEE_TOKEN
    owner, repo = info["owner"], info["repo"]
    for item in issues[:50]:
        if item["fix_hashes"]:
            continue
        if info["platform"] == "github":
            url = f"https://api.github.com/repos/{owner}/{repo}/issues/{item['number']}/events?per_page=100"
        else:
            url = f"https://gitee.com/api/v5/repos/{owner}/{repo}/issues/{item['number']}/events?per_page=100"
        try:
            _, events = _get(url, token)
        except (PlatformError, LookupError):
            continue
        for event in events or []:
            commit_id = event.get("commit_id")
            if commit_id and commit_id in commit_hashes and commit_id not in item["fix_hashes"]:
                item["fix_hashes"].append(commit_id)
    return sum(1 for item in issues if item["fix_hashes"])