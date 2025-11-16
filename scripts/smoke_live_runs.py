"""Smoke test for live_runs: start a run, check status, then stop it.

Run from repository root:
  python scripts/smoke_live_runs.py
"""
import time
import requests
import json

BASE = 'http://127.0.0.1:5000'

def main():
    payload = {
        'symbols': ['BTCUSDT'],
        'timeframes': ['1m'],
        'strategy': 'strategy_weighted',
        'leverage': 10,
        'auto_topup': True
    }
    print('Starting live run...')
    r = requests.post(BASE + '/api/live_runs/start', json=payload, timeout=30)
    print('start response:', r.status_code, r.text)
    data = r.json()
    if data.get('status') != 'ok':
        print('Start failed')
        return
    run = data['run']
    run_id = run['run_id']
    time.sleep(2)
    print('Querying status...')
    r = requests.get(BASE + f'/api/live_runs/{run_id}/status', timeout=10)
    print('status:', r.status_code, r.text)
    print('Stopping run...')
    r = requests.post(BASE + '/api/live_runs/stop', json={'run_id': run_id}, timeout=10)
    print('stop response:', r.status_code, r.text)


if __name__ == '__main__':
    main()
