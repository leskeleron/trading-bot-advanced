"""
Start everything: Flask server + Live Executor + Auto-monitoring.
This is the single entry point for the full trading system.
Usage: python scripts\start_all.py
"""
import subprocess
import time
import sys
import os
import importlib.util
from pathlib import Path

proj_root = str(Path(__file__).resolve().parents[1])
os.chdir(proj_root)
sys.path.insert(0, proj_root)  # Ensure imports work

print("=" * 70)
print("TRADING SYSTEM: Full Stack Initialization")
print("=" * 70)
print()

# Step 1: Start Flask in background
print("1️⃣  Starting Flask server...")
flask_proc = subprocess.Popen([sys.executable, "app.py"], 
                              stdout=subprocess.PIPE, 
                              stderr=subprocess.PIPE)
time.sleep(3)  # wait for Flask to boot
print("   ✅ Flask started (PID: {})".format(flask_proc.pid))
print()

# Step 2: Start Executor in background
print("2️⃣  Starting Live Executor (Top-50 symbols, 4 timeframes)...")
spec = importlib.util.spec_from_file_location('live_executor', str(Path(proj_root) / 'live_executor.py'))
le = importlib.util.module_from_spec(spec)
sys.modules['live_executor'] = le
spec.loader.exec_module(le)

# Stop any running executor first
try:
    le.stop_live_execution()
except Exception:
    pass

# Start executor with safe defaults
res = le.start_live_execution(
    symbols='ALL',
    strategy_name='strategy_weighted',
    timeframe='1h',
    timeframes=['1m','5m','15m','1h'],
    throttle_sec=0.3,
    leverage=20,
    top_n=50  # Safe default: top 50 by volume
)

if res.get('status') == 'ok':
    print("   ✅ Executor started with Top-50 symbols")
else:
    print("   ❌ Executor failed: {}".format(res.get('message')))
    sys.exit(1)

print()
print("=" * 70)
print("🚀 TRADING SYSTEM IS LIVE")
print("=" * 70)
print()
print("📊 Dashboard: http://127.0.0.1:5000/live_trading")
print()
print("📈 Status:")
print("   • Capital: $2.00 USD (locked)")
print("   • Per Trade: $0.20 USD × 10 max = $2.00 total")
print("   • Leverage: 20x")
print("   • Symbols: Top-50 by 24h volume")
print("   • Timeframes: 1m, 5m, 15m, 1h")
print("   • Cooldown: 5 min per symbol (prevent flip-flop)")
print("   • Workers: 4 concurrent fetch threads")
print()
print("⚙️  Configuration: trading_config.py")
print("📋 Logs: data/live_exec.log")
print("💾 State: data/live_exec_state.json")
print("🏆 Leaderboard: data/leaderboard.json")
print()
print("=" * 70)
print("Press Ctrl+C to stop all systems")
print("=" * 70)
print()

# Step 3: Monitor and keep alive
try:
    while True:
        # Check Flask is still running
        if flask_proc.poll() is not None:
            print("❌ Flask crashed. Exiting...")
            sys.exit(1)
        
        # Check executor is still running
        status = le.get_live_status()
        if not status.get('executor', {}).get('running'):
            print("⚠️  Executor stopped. Consider restarting: python scripts\call_start_direct.py")
        
        time.sleep(30)  # check every 30s

except KeyboardInterrupt:
    print()
    print("Shutting down...")
    try:
        le.stop_live_execution()
        print("✅ Executor stopped")
    except Exception:
        pass
    
    flask_proc.terminate()
    flask_proc.wait(timeout=5)
    print("✅ Flask stopped")
    print()
    print("Goodbye! 👋")
    sys.exit(0)
