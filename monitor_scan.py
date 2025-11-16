#!/usr/bin/env python3
"""
Monitor the mega-scan progress in real-time.
Run this in another terminal to see live updates.
"""
import scan_engine
import time
import sys
from datetime import datetime

print("=" * 100)
print("MONITOR DE ESCANEO EN TIEMPO REAL")
print("=" * 100)
print()

update_count = 0
prev_completed = 0

try:
    while True:
        state = scan_engine.get_state()
        running = state.get('running', False)
        completed = state.get('completed', 0)
        total = state.get('total_tasks', 0)
        progress = state.get('progress', 0.0)
        current = state.get('current', {})
        started = state.get('started_at', '')
        stopped = state.get('stopped_at', '')
        
        # Clear and print header
        if update_count > 0:
            print("\033[2J\033[H")  # ANSI clear screen (works on many terminals)
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ESTADO DEL SCAN")
        print("=" * 100)
        print(f"Estado:            {'🟢 CORRIENDO' if running else '🔴 DETENIDO'}")
        print(f"Iniciado:          {started}")
        if stopped:
            print(f"Detenido:          {stopped}")
        print()
        print(f"Progreso:          {completed}/{total} completados ({progress*100:.1f}%)")
        
        # Progress bar
        bar_width = 50
        filled = int(bar_width * progress)
        bar = '█' * filled + '░' * (bar_width - filled)
        print(f"Barra:             [{bar}]")
        print()
        
        if current:
            print(f"Procesando:        {current.get('symbol', '?')} × {current.get('timeframe', '?')} (#{current.get('idx', '?')})")
        print()
        
        # Stats
        if completed > 0:
            items_per_sec = completed / max(1, (time.time() - (datetime.fromisoformat(started.replace('Z', '+00:00')).timestamp())))
            if items_per_sec > 0:
                remaining = (total - completed) / items_per_sec
                print(f"Velocidad:         {items_per_sec:.2f} items/seg")
                print(f"Tiempo restante:   ~{int(remaining//3600):02d}h {int((remaining%3600)//60):02d}m {int(remaining%60):02d}s")
        print()
        
        # Sample last few results
        results = scan_engine.fetch_results(5)
        if results:
            print("Últimos 5 resultados:")
            print("-" * 100)
            for r in results[-5:]:
                sym = r.get('symbol', '?')
                tf = r.get('timeframe', '?')
                if r.get('error'):
                    print(f"  ❌ {sym:10s} {tf:4s} - Error: {r['error']}")
                elif r.get('result'):
                    pnl = r['result'].get('total_pnl', '?')
                    trades = len(r['result'].get('trades', []))
                    print(f"  ✅ {sym:10s} {tf:4s} - PnL: {pnl:>8.2f} | Trades: {trades:3d}")
        
        print()
        print("=" * 100)
        
        if not running:
            print("✅ Scan completado!")
            print()
            print("Resumen final disponible en:")
            print("  data/sim_scan_results.jsonl")
            break
        
        update_count += 1
        time.sleep(5)  # Update every 5 seconds

except KeyboardInterrupt:
    print("\n\n❌ Monitor detenido por el usuario")
    sys.exit(0)
