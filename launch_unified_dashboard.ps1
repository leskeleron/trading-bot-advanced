#!/usr/bin/env pwsh
<#
.SYNOPSIS
Launch unified trading dashboard with automatic browser open
.DESCRIPTION
Starts the Flask dashboard server and opens the unified dashboard in the default browser
#>

param(
    [int]$Port = 5000,
    [switch]$NoBrowser
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = if ($scriptDir -eq $PSScriptRoot) { $scriptDir } else { $PSScriptRoot }

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "⚡ UNIFIED TRADING DASHBOARD LAUNCHER" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "❌ ERROR: Python not found in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.x or add it to PATH" -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Python found: $(python --version)" -ForegroundColor Green

# Check if requirements are installed
Write-Host "📦 Checking dependencies..." -ForegroundColor Cyan
python -c "import flask; import flask_socketio" -ErrorAction SilentlyContinue
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Missing dependencies. Installing from requirements.txt..." -ForegroundColor Yellow
    python -m pip install -r "$projectRoot\requirements.txt" -q
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
}

# Start dashboard
Write-Host ""
Write-Host "🚀 Starting dashboard on port $Port..." -ForegroundColor Cyan
Write-Host ""

$dashboardUrl = "http://localhost:$Port/dashboard"

# Open browser if not disabled
if (-not $NoBrowser) {
    Write-Host "🌐 Opening browser in 2 seconds..." -ForegroundColor Green
    Start-Sleep -Seconds 2
    Start-Process $dashboardUrl
}

# Start Flask app
Write-Host "📍 Dashboard: $dashboardUrl" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

cd $projectRoot
python app.py
