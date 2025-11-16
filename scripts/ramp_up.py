"""Ramp-up test for live executor.
Starts the executor in stages: Top-50 -> Top-100 -> Top-200 (configurable), runs each stage for a short period, collects status and leaderboard, then stops.
Usage: python scripts\ramp_up.py
"""
import importlib.util
import sys
import time
from pathlib import Path

proj_root = str(Path(__file__).resolve().parents[1])
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)

spec = importlib.util.spec_from_file_location('live_executor', str(Path(__file__).resolve().parents[1] / 'live_executor.py'))
le = importlib.util.module_from_spec(spec)
sys.modules['live_executor'] = le
spec.loader.exec_module(le)

stages = [50]
# seconds to run each stage (short for smoke test)
stage_seconds = 30

print('Ramp-up test: stages=', stages, 'stage_seconds=', stage_seconds)

try:
    # ensure stopped first
    try:
        le.stop_live_execution()
    except Exception:
        pass

    for top in stages:
        print('--- Starting stage top_n=', top)
        res = le.start_live_execution(symbols='ALL', strategy_name='strategy_weighted', timeframe='1h', timeframes=['1m','5m','15m','1h'], throttle_sec=0.3, leverage=20, top_n=top)
        print('Start result:', res)
        # wait a bit while it runs
        for i in range(stage_seconds):
            time.sleep(1)
            if i % 5 == 0:
                status = le.get_live_status()
                print('Status snapshot:', status.get('executor', {}).get('status_msg'), '| symbols_count=', len(status.get('executor', {}).get('symbols') or []))
        print('--- Stopping stage top_n=', top)
        le.stop_live_execution()
        time.sleep(2)

    print('Ramp-up test completed.')
except Exception as e:
    import traceback
    traceback.print_exc()
    print('Ramp-up exception:', e)
    try:
        le.stop_live_execution()
    except Exception:
        pass
