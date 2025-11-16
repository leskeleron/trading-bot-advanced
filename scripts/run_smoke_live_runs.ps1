$ErrorActionPreference = 'Stop'
Write-Host "Running smoke test for live_runs (python script)"
python .\scripts\smoke_live_runs.py
if ($LASTEXITCODE -ne 0) { Write-Host "Smoke test returned code $LASTEXITCODE"; exit $LASTEXITCODE }
Write-Host "Smoke test finished"
