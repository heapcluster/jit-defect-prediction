$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path

Write-Host "=== 集成测试 ===" -ForegroundColor Cyan
python -m pytest -c test/integration_test/pytest.ini test/integration_test
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "集成测试全部通过。" -ForegroundColor Green
