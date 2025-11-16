# PowerShell helper to run the monitor in background and redirect logs
# Usage: .\run_monitor.ps1

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
$python = "C:/Users/JHONS/AppData/Local/Programs/Python/Python311/python.exe"
$script = Join-Path $root '..\main.py'
$log = Join-Path $root '..\data\monitor.log'

# Ensure data directory exists
New-Item -ItemType Directory -Force -Path (Join-Path $root '..\data') | Out-Null

Start-Process -FilePath $python -ArgumentList "`"$script`"" -WorkingDirectory (Join-Path $root '..') -NoNewWindow -RedirectStandardOutput $log -RedirectStandardError $log
Write-Host "Monitor started in background. Logs: $log"