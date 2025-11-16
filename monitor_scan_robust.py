#!/usr/bin/env python3
"""
Real-time mega-scan monitor that reads from data/scan_state.json
Run this in another terminal for live updates.
"""
import json
import time
import os
import sys
from datetime import datetime, timedelta

def format_time(seconds):
    """Format seconds into HH:MM:SS"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}h {m:02d}m {s:02d}s"

def get_scan_state():
    """Read scan state from JSON file"""
    state_file = "data/scan_state.json"
    if not os.path.exists(state_file):
        return None
    try:
        with open(state_file, 'r') as f:
            return json.load(f)
    except Exception:
        return None

def get_results_count():
    """Count lines in results JSONL file"""
    results_file = "data/sim_scan_results.jsonl"
    if not os.path.exists(results_file):
        return 0
    try:
        with open(results_file, 'r') as f:
            return sum(1 for _ in f)
    except Exception:
        return 0

def main():
    print("=" * 100)
    print("MEGA-SCAN MONITOR EN TIEMPO REAL")
    print("=" * 100)
    print()
    
    update_count = 0
    last_completed = 0
    
    try:
        while True:
            state = get_scan_state()
            
            if not state:
                print("[WAITING] No state file found. Scan may not have started yet...")
                time.sleep(2)
                continue
            
            running = state.get('running', False)
            completed = state.get('completed', 0)
            total = state.get('total_tasks', 0)
            progress = state.get('progress', 0.0)
            current = state.get('current', {})
            started = state.get('started_at', '')
            stopped = state.get('stopped_at', '')
            
            # Calculate elapsed time
            try:
                start_dt = datetime.fromisoformat(started.replace('Z', '+00:00'))
                elapsed = (datetime.now(start_dt.tzinfo) - start_dt).total_seconds()
            except Exception:
                elapsed = 0
            
            # Calculate rate and ETA
            if elapsed > 0 and completed > 0:
                rate = completed / elapsed
                remaining = (total - completed) / rate if rate > 0 else 0
            else:
                rate = 0
                remaining = 0
            
            # Clear screen (cross-platform)
            if update_count > 0:
                os.system('cls' if os.name == 'nt' else 'clear')
            
            # Print header
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] SCAN MONITOR")
            print("=" * 100)
            
            # Status
            status_str = "[RUNNING]" if running else "[STOPPED]"
            print(f"Estado: {status_str}")
            print(f"Iniciado: {started}")
            if stopped:
                print(f"Detenido: {stopped}")
            print()
            
            # Progress
            print(f"Completados: {completed}/{total}")
            if total > 0:
                print(f"Progreso: {progress*100:.1f}%")
                
                # Progress bar
                bar_width = 60
                filled = int(bar_width * progress)
                bar = '[' + '=' * filled + '-' * (bar_width - filled) + ']'
                print(f"Barra: {bar}")
            print()
            
            # Current task
            if current:
                sym = current.get('symbol', '?')
                tf = current.get('timeframe', '?')
                idx = current.get('idx', '?')
                print(f"Actual: {sym} {tf} (#{idx})")
            print()
            
            # Stats
            print(f"Tiempo transcurrido: {format_time(elapsed)}")
            if rate > 0:
                print(f"Velocidad: {rate:.2f} items/seg")
                print(f"Tiempo restante: {format_time(remaining)}")
            print()
            
            # Results count
            results_count = get_results_count()
            print(f"Resultados guardados: {results_count}")
            print()
            
            # Recent results
            results_file = "data/sim_scan_results.jsonl"
            if os.path.exists(results_file):
                print("Ultimos 5 resultados:")
                print("-" * 100)
                try:
                    lines = []
                    with open(results_file, 'r') as f:
                        for line in f:
                            lines.append(line.strip())
                    
                    for line in lines[-5:]:
                        try:
                            r = json.loads(line)
                            sym = r.get('symbol', '?')
                            tf = r.get('timeframe', '?')
                            if r.get('error'):
                                print(f"  [ERROR] {sym} {tf} - {r['error']}")
                            elif r.get('result'):
                                pnl = r['result'].get('total_pnl', '?')
                                trades = len(r['result'].get('trades', []))
                                print(f"  [OK] {sym:10s} {tf:4s} - PnL: {pnl:>10.2f} | Trades: {trades:3d}")
                        except Exception:
                            pass
                except Exception:
                    pass
            
            print()
            print("=" * 100)
            
            if not running:
                print("[COMPLETE] Scan terminado!")
                print()
                print("Ejecutar analisis con:")
                print("  python .\\analyze_scan_results.py")
                break
            
            update_count += 1
            time.sleep(5)
    
    except KeyboardInterrupt:
        print("\n[INTERRUPTED] Monitor detenido por el usuario")
        sys.exit(0)

if __name__ == '__main__':
    main()
