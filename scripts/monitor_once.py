#!/usr/bin/env python3
"""Print a single snapshot of notifications.log and opened_from_scan.json and exit.
Useful for quick checks or CI that captures output once.
"""
import os
import json

BASE = os.path.dirname(os.path.dirname(__file__))
LOG = os.path.join(BASE, 'data', 'notifications.log')
OPENED = os.path.join(BASE, 'data', 'opened_from_scan.json')

def tail(path, n=40):
    if not os.path.exists(path):
        return ['(missing)']
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.read().splitlines()
    return lines[-n:]

def read_opened():
    if not os.path.exists(OPENED):
        return []
    try:
        with open(OPENED, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        return [f'(error reading opened: {e})']

def main():
    print('--- last 40 notifications ---')
    for l in tail(LOG, 40):
        print(l)
    print('\n--- opened_from_scan.json ---')
    opened = read_opened()
    if isinstance(opened, list):
        print(json.dumps(opened, indent=2, ensure_ascii=False))
    else:
        print(opened)

if __name__ == '__main__':
    main()
