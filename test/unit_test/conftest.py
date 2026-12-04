"""单元测试公共配置：路径注入与外部依赖 Stub。"""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"

for _path in (ROOT, BACKEND):
    _text = str(_path)
    if _text not in sys.path:
        sys.path.insert(0, _text)

# GitPython 是外部依赖；单测只保留最小接口，禁止读取真实仓库或联网。
if "git" not in sys.modules:
    _git_stub = types.ModuleType("git")
    _git_stub.Repo = type("Repo", (), {})
    _git_exc = types.ModuleType("git.exc")
    _git_exc.GitCommandError = type("GitCommandError", (Exception,), {})
    _git_stub.exc = _git_exc
    sys.modules["git"] = _git_stub
    sys.modules["git.exc"] = _git_exc

if "data_model.gitops" not in sys.modules:
    _gitops_stub = types.ModuleType("data_model.gitops")
    _gitops_stub.parse_repo_url = lambda url: {"repo_url": url}
    _gitops_stub.cache_dir = lambda info: Path("/nonexistent-git-cache")
    _gitops_stub.local_datetime = lambda value: value
    _gitops_stub.file_diff_stats = lambda commit: {}
    sys.modules["data_model.gitops"] = _gitops_stub
