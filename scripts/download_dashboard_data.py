#!/usr/bin/env python3
"""
Dashboard Data Downloader
Download and export dashboard data in multiple formats (CSV, JSON, Parquet).
"""
import os
import sys
import json
import csv
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

import requests

BASE_URL = os.getenv('LOCAL_API_URL', 'http://127.0.0.1:5000')
DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'exports')


def ensure_export_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def download_pnl_history(points=1000, pair_points=100, top_n=50):
    """Download PnL history from API."""
    try:
        url = f"{BASE_URL}/api/pnl_history?points={points}&pair_points={pair_points}&top={top_n}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"Error downloading PnL history: {e}")
        return None


def download_scan_results(last_n=500):
    """Download scan results from API."""
    try:
        url = f"{BASE_URL}/api/scan_results?last={last_n}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"Error downloading scan results: {e}")
        return None


def download_sim_positions():
    """Download simulator positions from API."""
    try:
        url = f"{BASE_URL}/api/sim_positions"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"Error downloading sim positions: {e}")
        return None


def export_pnl_as_csv(data):
    """Export PnL history as CSV."""
    if not data:
        return None
    ensure_export_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(DATA_DIR, f'pnl_history_{timestamp}.csv')
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # Header
            pairs = [p['symbol'] for p in data.get('pairs', [])]
            header = ['timestamp', 'total_pnl'] + pairs
            writer.writerow(header)
            
            # Data rows
            history = data.get('history', [])
            for row in history:
                ts = row.get('time', '')
                total = row.get('total', 0)
                row_data = [ts, total]
                # Add pair PnL for each timestamp (estimated from history)
                for pair in pairs:
                    row_data.append('')  # Placeholder
                writer.writerow(row_data)
        
        print(f"✅ PnL history exported to {filename}")
        return filename
    except Exception as e:
        print(f"Error exporting PnL CSV: {e}")
        return None


def export_pnl_as_json(data):
    """Export PnL history as JSON."""
    if not data:
        return None
    ensure_export_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(DATA_DIR, f'pnl_history_{timestamp}.json')
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✅ PnL history exported to {filename}")
        return filename
    except Exception as e:
        print(f"Error exporting PnL JSON: {e}")
        return None


def export_scan_results_as_csv(data):
    """Export scan results as CSV."""
    if not data or 'results' not in data:
        return None
    ensure_export_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(DATA_DIR, f'scan_results_{timestamp}.csv')
    
    try:
        results = data.get('results', [])
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            if not results:
                print("No scan results to export")
                return None
            
            # Detect keys from first result
            keys = ['symbol', 'timeframe', 'result']
            writer = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
            writer.writeheader()
            for r in results:
                row = {
                    'symbol': r.get('symbol', ''),
                    'timeframe': r.get('timeframe', ''),
                    'result': json.dumps(r.get('result', {})) if r.get('result') else '',
                }
                writer.writerow(row)
        
        print(f"✅ Scan results exported to {filename}")
        return filename
    except Exception as e:
        print(f"Error exporting scan results CSV: {e}")
        return None


def export_scan_results_as_json(data):
    """Export scan results as JSON."""
    if not data:
        return None
    ensure_export_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(DATA_DIR, f'scan_results_{timestamp}.json')
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✅ Scan results exported to {filename}")
        return filename
    except Exception as e:
        print(f"Error exporting scan results JSON: {e}")
        return None


def export_sim_positions_as_json(data):
    """Export simulator positions as JSON."""
    if not data:
        return None
    ensure_export_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(DATA_DIR, f'sim_positions_{timestamp}.json')
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✅ Sim positions exported to {filename}")
        return filename
    except Exception as e:
        print(f"Error exporting sim positions JSON: {e}")
        return None


def main():
    print("=== Dashboard Data Downloader ===\n")
    print(f"Connecting to {BASE_URL}...\n")
    
    # Download all data
    print("📥 Downloading data...")
    pnl_data = download_pnl_history(points=1000, pair_points=100, top_n=20)
    scan_data = download_scan_results(last_n=500)
    sim_data = download_sim_positions()
    
    # Export
    print("\n💾 Exporting data...\n")
    exports = []
    
    if pnl_data:
        exports.append(export_pnl_as_csv(pnl_data))
        exports.append(export_pnl_as_json(pnl_data))
    
    if scan_data:
        exports.append(export_scan_results_as_csv(scan_data))
        exports.append(export_scan_results_as_json(scan_data))
    
    if sim_data:
        exports.append(export_sim_positions_as_json(sim_data))
    
    # Summary
    successful = [e for e in exports if e is not None]
    print(f"\n✅ Exported {len(successful)}/{len(exports)} files to {DATA_DIR}")
    print("\nFiles ready for dashboards (Google Sheets, Tableau, Excel, etc.)")


if __name__ == '__main__':
    main()
