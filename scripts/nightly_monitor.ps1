param(
    [int]$IntervalMinutes = 30
)

# Nightly monitor: polls the API and writes periodic JSON summaries to data/reports
$repo = Split-Path -Parent $MyInvocation.MyCommand.Definition | Resolve-Path | ForEach-Object { Join-Path $_ '..' } | Resolve-Path
Set-Location $repo

if (-not (Test-Path .\data\reports)) {
    New-Item -ItemType Directory -Path .\data\reports | Out-Null
}

Write-Host "Starting nightly monitor. Writing summaries every $IntervalMinutes minutes to data/reports"

while ($true) {
    try {
        $ts = (Get-Date).ToString('yyyyMMdd_HHmmss')
        $out = @{}
        $out.scan_status = Invoke-RestMethod -Uri http://127.0.0.1:5000/api/scan_status -Method Get -ErrorAction Stop
        $out.scan_summary = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/scan_summary_by_timeframe?last=10000" -Method Get -ErrorAction Stop
        $out.pair_progress = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/pair_progress" -Method Get -ErrorAction Stop
        $path = Join-Path .\data\reports "summary_$ts.json"
        $out | ConvertTo-Json -Depth 6 | Out-File -FilePath $path -Encoding utf8
        Write-Host "Wrote summary $path"
    } catch {
        Write-Warning "Monitor error: $_"
    }
    Start-Sleep -Seconds ($IntervalMinutes * 60)
}
