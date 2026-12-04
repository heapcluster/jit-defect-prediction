$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path

Write-Host "=== Integration tests ===" -ForegroundColor Cyan
python -m pytest -c test/integration_test/pytest.ini test/integration_test
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "All integration tests passed." -ForegroundColor Green
