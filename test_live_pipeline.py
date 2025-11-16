#!/usr/bin/env python3
"""
Integration test: verify full live pipeline works.
1. Start a quick scan
2. Wait for results
3. Run aggregator
4. Verify pair_progress.json is generated
5. Verify Flask /api/pair_progress endpoint returns data
"""
import os
import json
import time
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
REPORTS_DIR = DATA_DIR / 'reports'
REPORT_FILE = REPORTS_DIR / 'pair_progress.json'

def log(msg):
    print(f"[TEST] {msg}")

log("=" * 70)
log("LIVE PIPELINE INTEGRATION TEST")
log("=" * 70)

# Test 1: Start a quick scan
log("\n1. Starting quick scan (3 symbols, 1h timeframe)...")
os.chdir(BASE_DIR)
result = subprocess.run(
    [sys.executable, 'scripts/launch_full_scan_all_pairs.py', 
     '--max_symbols', '3', '--timeframes', '1h', '--limit', '100'],
    capture_output=True, text=True, timeout=10
)
if 'Scan started' in result.stdout:
    log("✅ Scan started successfully")
else:
    log(f"❌ Scan start failed: {result.stderr}")
    sys.exit(1)

# Test 2: Wait for results to accumulate
log("\n2. Waiting 20 seconds for scan results to accumulate...")
time.sleep(20)
log("✅ Wait complete")

# Test 3: Run aggregator
log("\n3. Running aggregator to generate pair_progress report...")
result = subprocess.run(
    [sys.executable, 'scripts/aggregate_pair_progress.py'],
    capture_output=True, text=True, timeout=60
)
if result.returncode == 0 and 'Reports written' in result.stdout:
    log("✅ Aggregator ran successfully")
else:
    log(f"❌ Aggregator failed: {result.stderr}")
    sys.exit(1)

# Test 4: Verify pair_progress.json exists and is valid
log("\n4. Verifying pair_progress.json is generated...")
if not REPORT_FILE.exists():
    log(f"❌ pair_progress.json not found at {REPORT_FILE}")
    sys.exit(1)

try:
    with open(REPORT_FILE, 'r', encoding='utf-8', errors='replace') as f:
        data = json.load(f)
    
    if 'pairs' not in data:
        log("❌ pair_progress.json missing 'pairs' key")
        sys.exit(1)
    
    pair_count = len(data.get('pairs', []))
    log(f"✅ pair_progress.json is valid with {pair_count} pair records")
    
    # Try to find and display a sample pair with data
    sample_found = False
    for pair, series in data.get('pairs', {}).items():
        if isinstance(series, (list, dict)) and len(series) > 0:
            if isinstance(series, list):
                latest_pnl = series[-1].get('pnl', 'N/A') if isinstance(series[-1], dict) else 'N/A'
            else:
                latest_pnl = 'N/A'
            log(f"   Sample: {pair} with {len(series) if isinstance(series, list) else '?'} records - Latest PnL: {latest_pnl}")
            sample_found = True
            break
    
    if not sample_found:
        log("   (No pairs with data available yet)")
except Exception as e:
    log(f"❌ Error reading pair_progress.json: {e}")
    sys.exit(1)

# Test 5: Test Flask endpoint (start app and test it)
log("\n5. Starting Flask app and testing /api/pair_progress endpoint...")
os.environ['BINANCE_MODE'] = 'testnet'
os.environ['DISABLE_BINANCE_API'] = '1'

# Import Flask and test locally
try:
    from app import app
    client = app.test_client()
    
    # Test the endpoint
    response = client.get('/api/pair_progress')
    
    if response.status_code != 200:
        log(f"❌ /api/pair_progress returned status {response.status_code}")
        sys.exit(1)
    
    resp_data = response.get_json()
    if resp_data.get('status') != 'ok':
        log(f"❌ /api/pair_progress returned status={resp_data.get('status')}")
        sys.exit(1)
    
    report = resp_data.get('report', {})
    report_pairs = report.get('pairs', [])
    log(f"✅ Flask endpoint works and returned {len(report_pairs)} pairs")
    
except Exception as e:
    log(f"❌ Flask test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 6: Verify dashboard_scan.html can be served
log("\n6. Verifying dashboard_scan.html is accessible...")
try:
    response = client.get('/dashboard_scan')
    if response.status_code == 200 and 'Dashboard Mega-Scan' in response.get_data(as_text=True):
        log("✅ dashboard_scan.html is accessible and contains expected title")
    else:
        log("❌ dashboard_scan.html returned unexpected content")
        sys.exit(1)
except Exception as e:
    log(f"❌ Failed to access dashboard_scan.html: {e}")
    sys.exit(1)

log("\n" + "=" * 70)
log("✅ ALL TESTS PASSED - LIVE PIPELINE IS FULLY FUNCTIONAL")
log("=" * 70)
log("\nTo start the live dashboard:")
log("1. Run: python app.py")
log("2. Open: http://localhost:5000/dashboard_scan")
log("3. Start a scan: python scripts/launch_full_scan_all_pairs.py --max_symbols 10 --timeframes 1h,4h")
log("4. Watch live updates every 5 seconds")
log("=" * 70)
