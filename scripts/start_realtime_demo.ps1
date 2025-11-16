# Start a realtime demo: fast aggregator + open dashboard
# Usage: run from repository root
param(
    [switch]$OpenBrowser,
    [switch]$Full
)

$cwd = Split-Path -Parent $MyInvocation.MyCommand.Definition
# Repository root is parent of scripts directory
$repoRoot = Resolve-Path (Join-Path $cwd "..")
Set-Location $repoRoot

# Safe defaults
$env:BINANCE_MODE = $env:BINANCE_MODE -or 'testnet'
$env:DISABLE_BINANCE_API = $env:DISABLE_BINANCE_API -or '1'

# Enable boot scan and set short aggregator interval for realtime demo
$env:START_SCAN_ON_BOOT = '1'
$env:START_AGGREGATOR_INTERVAL = '5'
# Limit symbols for demo to be polite by default; if -Full set, scan ALL symbols (0)
if ($Full) {
    $env:START_SCAN_MAX_SYMBOLS = '0'
} else {
    $env:START_SCAN_MAX_SYMBOLS = $env:START_SCAN_MAX_SYMBOLS -or '50'
}
# Use a reasonable strategy and limits
$env:START_SCAN_STRATEGY = $env:START_SCAN_STRATEGY -or 'strategy_weighted'
$env:START_SCAN_LIMIT = $env:START_SCAN_LIMIT -or '500'

# Bind locally
$env:BIND_HOST = '127.0.0.1'
$env:BIND_PORT = $env:BIND_PORT -or '5000'

Write-Host "Starting realtime demo: aggregator=${env:START_AGGREGATOR_INTERVAL}s, max_symbols=${env:START_SCAN_MAX_SYMBOLS}"

# Launch the Flask app (detached)
$python = Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue
if (-not $python) { $python = 'python' }
Start-Process -FilePath $python -ArgumentList '-u app.py' -WorkingDirectory $repoRoot
Start-Sleep -Seconds 3

# Optionally open the dashboard
if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:5000/dashboard_timeframes"
}

Write-Host "Realtime demo started. Check http://127.0.0.1:5000/dashboard_timeframes"