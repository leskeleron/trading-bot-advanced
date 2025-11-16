#!/usr/bin/env python3
"""Rebuild data/opened_from_scan.json from data/notifications.log

Scans the log for lines containing "OPENED" events and extracts keys like
"SYMBOL__TF" (or SYMBOL when TF missing) and writes a deduplicated JSON array
atomically to `data/opened_from_scan.json`.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(ROOT, 'data')
LOG_PATH = os.path.join(DATA_DIR, 'notifications.log')
OUT_PATH = os.path.join(DATA_DIR, 'opened_from_scan.json')

OPENED_RE = re.compile(r"OPENED\s+([A-Z0-9]+)(?:\s*\(([^)]+)\))?")
TF_KEY_RE = re.compile(r"([A-Z0-9]+)__([0-9]+[mhd])")

def extract_keys_from_line(line):
    # Try to find explicit SYMBOL__TF in the JSON-like payload
    keys = set()
    for m in TF_KEY_RE.finditer(line):
        keys.add(f"{m.group(1)}__{m.group(2)}")

    # Fallback: match OPENED SYMBOL (TF)
    m = OPENED_RE.search(line)
    if m:
        sym = m.group(1)
        tf = m.group(2)
        if tf:
            keys.add(f"{sym}__{tf}")
        else:
            keys.add(sym)

    return keys

def rebuild():
    if not os.path.exists(LOG_PATH):
        print(f"Log not found: {LOG_PATH}")
        return 1

    found = []
    seen = set()
    with open(LOG_PATH, 'r', encoding='utf-8', errors='ignore') as fh:
        for line in fh:
            if 'OPENED' not in line:
                continue
            for k in extract_keys_from_line(line):
                if k not in seen:
                    seen.add(k)
                    found.append(k)

    # Atomic write
    tmp = OUT_PATH + '.tmp'
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(found, fh, indent=2, ensure_ascii=False)
    # Replace
    os.replace(tmp, OUT_PATH)
    print(f"Wrote {len(found)} entries to {OUT_PATH}")
    if len(found) > 0:
        print(found[:50])
    return 0

if __name__ == '__main__':
    raise SystemExit(rebuild())
#!/usr/bin/env python3
"""
Rebuild data/opened_from_scan.json from data/notifications.log.
Searches for lines with "- OPENED SYMBOL (TF)" and extracts SYMBOL__TF keys.
Writes atomically to avoid corruption.
"""
import os
import re
import json
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(__file__))
LOG = os.path.join(BASE, 'data', 'notifications.log')
OUT = os.path.join(BASE, 'data', 'opened_from_scan.json')

pattern = re.compile(r'OPENED\s+([A-Z0-9]+)\s+\(([^)]*)\)')

if not os.path.exists(LOG):
    print('No notifications.log found at', LOG)
    sys.exit(1)

keys = set()
with open(LOG, 'r', encoding='utf-8', errors='ignore') as f:
    for line in f:
        m = pattern.search(line)
        if m:
            sym = m.group(1).strip()
            tf = m.group(2).strip()
            if tf.lower() in ('none', 'default', ''):
                key = sym
            else:
                key = f"{sym}__{tf}"
            keys.add(key)

keys_list = sorted(keys)
# atomic write
tmp = OUT + '.tmp'
try:
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(keys_list, f, ensure_ascii=False, indent=2)
    try:
        os.replace(tmp, OUT)
    except Exception:
        if os.path.exists(OUT):
            os.remove(OUT)
        os.rename(tmp, OUT)
    print(f"Rebuilt {OUT} with {len(keys_list)} entries at {datetime.utcnow().isoformat()}Z")
except Exception as e:
    print('Failed to write', OUT, e)
    sys.exit(2)

print('Sample (first 40):')
for k in keys_list[:40]:
    print(' -', k)
