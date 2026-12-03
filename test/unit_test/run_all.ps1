$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $Root

Write-Host '== Backend unit tests =='
python -m pytest -c test/unit_test/pytest.ini test/unit_test/tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== Frontend pure-function unit tests =='
node --test test/unit_test/tests/format.test.mjs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== Coverage report =='
python test/unit_test/coverage_run.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host 'All unit tests and coverage generation completed.'
