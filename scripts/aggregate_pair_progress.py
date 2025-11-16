#!/usr/bin/env python3
"""Aggregate scan results and pnl snapshots into per-pair PnL time series.

Produces `data/reports/pair_progress.json` and `data/reports/pair_progress.jsonl` (one JSON per line).
"""
import os
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
RESULTS_FILE = os.path.join(DATA_DIR, 'sim_scan_results.jsonl')
SNAPSHOT_FILE = os.path.join(DATA_DIR, 'pnl_snapshots.jsonl')
OUT_DIR = os.path.join(DATA_DIR, 'reports')
os.makedirs(OUT_DIR, exist_ok=True)


def read_jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def aggregate_from_snapshots(snapshots):
    # snapshots: list of snapshot dicts with 'timestamp' and 'pnl_per_pair'
    pair_hist = {}
    for snap in snapshots:
        ts = snap.get('timestamp')
        for pair, pnl in (snap.get('pnl_per_pair') or {}).items():
            pair_hist.setdefault(pair, []).append({'time': ts, 'pnl': float(pnl)})
    return pair_hist


def aggregate_from_scan_results(results):
    # results: list of scan results each with 'symbol','timeframe','result'
    # We'll compute total_pnl per symbol across TFs and timestamps
    pair_latest = {}
    pair_hist = {}
    for r in results:
        sym = r.get('symbol')
        ts = r.get('ts') or r.get('timestamp') or datetime.utcnow().isoformat() + 'Z'
        res = r.get('result') or {}
        total = res.get('total_pnl')
        if total is None and res.get('final_balance') is not None:
            try:
                total = float(res.get('final_balance')) - float(res.get('initial_balance', 1000.0))
            except Exception:
                total = None
        if total is None:
            continue
        pair_hist.setdefault(sym, []).append({'time': ts, 'pnl': float(total)})
        pair_latest[sym] = float(total)
    return pair_hist, pair_latest


def save_reports(pair_hist_snapshot, pair_hist_scan):
    out_path = os.path.join(OUT_DIR, 'pair_progress.json')
    merged = {}
    # merge both sources (concatenate lists)
    for k, v in pair_hist_snapshot.items():
        merged.setdefault(k, []).extend(v)
    for k, v in pair_hist_scan.items():
        merged.setdefault(k, []).extend(v)

    # sort each series by time
    for k in merged:
        try:
            merged[k].sort(key=lambda x: x['time'])
        except Exception:
            pass

    # write full JSON
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump({'generated_at': datetime.utcnow().isoformat() + 'Z', 'pairs': merged}, f, indent=2, ensure_ascii=False)

    # write JSONL (one line per pair)
    out_jl = os.path.join(OUT_DIR, 'pair_progress.jsonl')
    with open(out_jl, 'w', encoding='utf-8') as f:
        for pair, series in merged.items():
            f.write(json.dumps({'symbol': pair, 'series': series}, ensure_ascii=False) + '\n')

    print('Reports written to', out_path, out_jl)


def main():
    snapshots = read_jsonl(SNAPSHOT_FILE)
    results = read_jsonl(RESULTS_FILE)

    snap_hist = aggregate_from_snapshots(snapshots)
    scan_hist, scan_latest = aggregate_from_scan_results(results)

    save_reports(snap_hist, scan_hist)


if __name__ == '__main__':
    main()
