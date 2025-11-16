#!/usr/bin/env python3
"""Simple monitor: print last N lines of notifications.log and opened_from_scan.json every interval.

Run locally in a terminal: `python scripts/monitor_feed.py`
"""
import time
import os
import json

BASE = os.path.dirname(os.path.dirname(__file__))
LOG = os.path.join(BASE, 'data', 'notifications.log')
OPENED = os.path.join(BASE, 'data', 'opened_from_scan.json')

def tail_lines(path, n=40):
    if not os.path.exists(path):
        return ['(missing)']
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.read().splitlines()
        return lines[-n:]
    except Exception as e:
        return [f'(error reading {path}: {e})']

def read_opened():
    if not os.path.exists(OPENED):
        return []
    try:
        with open(OPENED, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        return [f'(error reading opened: {e})']

def main():
    interval = 5
    try:
        while True:
            os.system('cls' if os.name == 'nt' else 'clear')
            print('--- last 40 notifications ---')
            for l in tail_lines(LOG, 40):
                print(l)
            print('\n--- opened_from_scan.json ---')
            opened = read_opened()
            if isinstance(opened, list):
                print(json.dumps(opened, indent=2, ensure_ascii=False))
            else:
                print(opened)
            print('\n(Press Ctrl-C to quit)')
            time.sleep(interval)
    except KeyboardInterrupt:
        print('\nStopped monitor')

if __name__ == '__main__':
    main()
