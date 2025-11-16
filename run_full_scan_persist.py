#!/usr/bin/env python3
import os, json, time
import sys
sys.path.insert(0, os.getcwd())
import binance_client, scan_engine

# Ensure data dir
os.makedirs('data', exist_ok=True)

# Backup current state/log/results
ts = time.strftime('%Y%m%dT%H%M%S')
backup_dir = os.path.join('data', f'backup_{ts}')
try:
    os.makedirs(backup_dir, exist_ok=True)
    for fn in ('scan_state.json','sim_scan_results.jsonl','mega_scan.log'):
        if os.path.exists(os.path.join('data', fn)):
            try:
                import shutil
                shutil.copy2(os.path.join('data', fn), backup_dir)
            except Exception:
                pass
except Exception:
    pass

print('Fetching symbol list from Binance...')
client = binance_client.get_client()
info = client.futures_exchange_info()
syms = [s['symbol'] for s in info.get('symbols', []) if s.get('symbol','').endswith('USDT')]
print(f'Found {len(syms)} USDT symbols')

params = {
    'symbols': syms,
    'timeframes': ['1m','5m','15m','1h','4h','1d'],
    'strategy_module_name': 'strategy_weighted',
    'interval': '1h',
    'limit': 500,
    'use_atr_exits': True,
    'position_size_pct': 0.01,
    'atr_stop_mult': 1.5,
    'atr_take_mult': 3.0,
    'leverage': 1.0,
    'throttle_sec': 0.5,
    'max_symbols': None,
    'max_workers': 6,
    'cache_ttl': 3600
}

print('Starting full mega-scan (this will run in background)...')
# Stop any existing scan
try:
    scan_engine.stop_scan()
except Exception:
    pass

res = scan_engine.start_scan(**params)
print('start_scan result:', res)

# Persist state until finished
state_file = os.path.join('data','scan_state.json')
while True:
    try:
        state = scan_engine.get_state()
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print('Error writing state file:', e)
    if not state.get('running'):
        print('Scan finished (or not running). Exiting persister.')
        break
    time.sleep(5)

print('run_full_scan_persist.py complete')
