import os
import json
import csv

ROOT = os.path.dirname(os.path.dirname(__file__))
SNAPSHOT_FILE = os.path.join(ROOT, 'data', 'pnl_snapshots.jsonl')
OUT_CSV = os.path.join(ROOT, 'data', 'pnl_snapshots_expanded.csv')


def load_snapshots(path):
    snaps = []
    if not os.path.exists(path):
        return snaps
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            snaps.append(json.loads(line))
    return snaps


def export_expanded(snaps, out_path):
    # Collect all symbols
    symbols = set()
    for s in snaps:
        for sym in s.get('pnl_per_pair', {}).keys():
            symbols.add(sym)
    symbols = sorted(symbols)

    headers = ['timestamp', 'total_pnl', 'trades_count', 'positions_count'] + symbols
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for s in snaps:
            row = [s.get('timestamp'), s.get('total_pnl'), s.get('trades_count'), s.get('positions_count')]
            pnl_map = s.get('pnl_per_pair', {})
            for sym in symbols:
                row.append(pnl_map.get(sym, 0.0))
            writer.writerow(row)


if __name__ == '__main__':
    snaps = load_snapshots(SNAPSHOT_FILE)
    if not snaps:
        print('No snapshots found at', SNAPSHOT_FILE)
    else:
        export_expanded(snaps, OUT_CSV)
        print('Exported', len(snaps), 'snapshots to', OUT_CSV)
