#!/usr/bin/env python3
import json
import os

rf = os.path.join('data', 'sim_scan_results.jsonl')
groups = {}

print("\n" + "="*60)
print("ANÁLISIS DE RESULTADOS DEL SCAN")
print("="*60)

if not os.path.exists(rf):
    print("❌ Archivo de resultados no encontrado")
else:
    with open(rf, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
                tf = r.get('timeframe', 'unknown')
                groups.setdefault(tf, []).append(r)
            except Exception:
                continue
    
    print(f"\nTotal de resultados: {sum(len(v) for v in groups.values())}\n")
    print("Resultados por Timeframe:")
    for tf in sorted(groups.keys()):
        items = groups[tf]
        total_pnl = sum(float(r.get('result', {}).get('total_pnl', 0)) for r in items if r.get('result'))
        print(f"  {tf:>4}:  {len(items):>4} backtests  |  PnL Total: {total_pnl:>10.2f}")
    
    print(f"\n{'='*60}")
    print("TOP 10 PARES MÁS RENTABLES (de todos los TF):")
    print(f"{'='*60}\n")
    
    all_results = []
    for items in groups.values():
        all_results.extend(items)
    
    # Sort by PnL
    all_results.sort(key=lambda x: float(x.get('result', {}).get('total_pnl', 0)), reverse=True)
    
    for idx, r in enumerate(all_results[:10], 1):
        sym = r.get('symbol', 'N/A')
        tf = r.get('timeframe', 'N/A')
        pnl = float(r.get('result', {}).get('total_pnl', 0))
        print(f"  #{idx} {sym:>12} @ {tf:>3}  →  PnL: {pnl:>10.2f}")
    
    print(f"\n{'='*60}\n")
