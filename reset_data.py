import os
import shutil
from datetime import datetime

BASE = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE, 'data')
RAW_DIR = os.path.join(DATA_DIR, 'raw')

def backup_and_reset():
    ts = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
    backup_dir = os.path.join(DATA_DIR, f'backup_{ts}')
    os.makedirs(backup_dir, exist_ok=True)

    # Move files to backup
    files_to_backup = [
        'pnl_snapshots.jsonl',
        'pnl_snapshots.csv',
        'pnl_snapshots_expanded.csv',
        'pnl_plot.html'
    ]
    for fname in files_to_backup:
        src = os.path.join(DATA_DIR, fname)
        if os.path.exists(src):
            try:
                shutil.move(src, os.path.join(backup_dir, fname))
            except Exception as e:
                print(f'Could not move {src}: {e}')

    # Move raw folder if exists
    if os.path.exists(RAW_DIR):
        try:
            shutil.move(RAW_DIR, os.path.join(backup_dir, 'raw'))
        except Exception as e:
            print(f'Could not move raw dir: {e}')

    # Recreate data directory contents
    os.makedirs(DATA_DIR, exist_ok=True)
    # Create empty pnl_snapshots.jsonl
    snapshot_file = os.path.join(DATA_DIR, 'pnl_snapshots.jsonl')
    with open(snapshot_file, 'w', encoding='utf-8') as f:
        f.write('')

    # Create placeholders for csv and expanded csv
    open(os.path.join(DATA_DIR, 'pnl_snapshots.csv'), 'w', encoding='utf-8').close()
    open(os.path.join(DATA_DIR, 'pnl_snapshots_expanded.csv'), 'w', encoding='utf-8').close()
    # Remove any old plot
    plot_path = os.path.join(DATA_DIR, 'pnl_plot.html')
    if os.path.exists(plot_path):
        try:
            os.remove(plot_path)
        except Exception:
            pass

    print(f'Backup created at {backup_dir}. Data reset to zero.')

if __name__ == '__main__':
    backup_and_reset()
