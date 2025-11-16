import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(__file__))
SNAPSHOT_FILE = os.path.join(ROOT, 'data', 'pnl_snapshots.jsonl')
CSV_FILE = os.path.join(ROOT, 'data', 'pnl_snapshots.csv')


def load_snapshots(path):
    snapshots = []
    if not os.path.exists(path):
        return snapshots
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            snapshots.append(json.loads(line))
    return snapshots


def export_csv(snapshots, csv_path):
    # Columns: timestamp,total_pnl,trades_count,positions_count,pnl_per_pair(json)
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp', 'total_pnl', 'trades_count', 'positions_count', 'pnl_per_pair'])
        for s in snapshots:
            writer.writerow([s.get('timestamp'), s.get('total_pnl'), s.get('trades_count'), s.get('positions_count'), json.dumps(s.get('pnl_per_pair', {}), ensure_ascii=False)])


if __name__ == '__main__':
    snaps = load_snapshots(SNAPSHOT_FILE)
    if not snaps:
        print('No snapshots found at', SNAPSHOT_FILE)
    else:
        export_csv(snaps, CSV_FILE)
        print('Exported', len(snaps), 'snapshots to', CSV_FILE)
