# Start dashboard and optionally start full scan
# Usage: run from repository root in PowerShell
# Example: .\scripts\start_dashboard_and_scan.ps1 -PublicAccess:$false -OpenBrowser:$true
param(
    [switch]$PublicAccess,
    [switch]$OpenBrowser
)

$cwd = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $cwd

# Ensure environment variables for safe dev (use testnet and disable real API by default)
$env:BINANCE_MODE = $env:BINANCE_MODE -or 'testnet'
$env:DISABLE_BINANCE_API = $env:DISABLE_BINANCE_API -or '1'

# Configure boot-scan behavior: enable by default when launching with this script
$env:START_SCAN_ON_BOOT = '1'
# Keep defaults for timeframes and other options, or override before launching
if ($PublicAccess) {
    $env:BIND_HOST = '0.0.0.0'
} else {
    $env:BIND_HOST = $env:BIND_HOST -or '127.0.0.1'
}
$env:BIND_PORT = $env:BIND_PORT -or '5000'

Write-Host "Starting Flask app (host=$env:BIND_HOST port=$env:BIND_PORT). Testnet mode: $env:BINANCE_MODE; DISABLE_BINANCE_API=$env:DISABLE_BINANCE_API"

# Start the Flask app in a new window (detached)
$python = Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue
if (-not $python) { $python = 'python' }
$startInfo = "-u app.py"
Start-Process -FilePath $python -ArgumentList $startInfo -WorkingDirectory $cwd

Start-Sleep -Seconds 2

# Optionally open browser
if ($OpenBrowser) {
    Start-Process "http://$($env:BIND_HOST):$($env:BIND_PORT)/dashboard_timeframes"
}

Write-Host "Flask app launched. Use logs/console to monitor."
Write-Host "To stop scans: use API POST /api/stop_scan or stop the python process."