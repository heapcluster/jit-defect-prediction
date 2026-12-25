$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $Root

Write-Host '== 后端单元测试 =='
python -m pytest -c test/unit_test/pytest.ini test/unit_test/tests/backend
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== 前端纯函数单元测试 =='
node --test test/unit_test/tests/frontend/format.test.mjs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== 生成覆盖率报告 =='
python test/unit_test/generate_coverage.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '单元测试和覆盖率报告均已生成。'
