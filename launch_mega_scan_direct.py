#!/usr/bin/env python3
"""
Direct mega-scan launcher — calls scan_engine.start_scan directly without HTTP.
"""
import sys
import os
import json
sys.path.insert(0, os.getcwd())

import scan_engine

print("=" * 80)
print("MEGA-SCAN: Todos los pares USDT × Todas las temporalidades")
print("=" * 80)
print()

# Start scan
result = scan_engine.start_scan(
    symbols=None,  # None => fetch all USDT pairs from Binance
    timeframes=['1m', '5m', '15m', '1h', '4h', '1d'],
    strategy_module_name='strategy_weighted',
    interval='1h',
    limit=500,
    use_atr_exits=True,
    position_size_pct=0.01,
    atr_stop_mult=1.5,
    atr_take_mult=3.0,
    leverage=1.0,
    throttle_sec=0.5,
    max_symbols=None,  # None => all symbols
    max_workers=6,
    cache_ttl=3600
)

print("✅ Scan iniciado:")
print(json.dumps(result, indent=2))
print()
print("Estado actual:")
state = scan_engine.get_state()
print(json.dumps(state, indent=2))
print()
print("💡 Monitorear desde otro terminal:")
print("  - Estado: python -c \"import scan_engine; import json; print(json.dumps(scan_engine.get_state(), indent=2))\"")
print("  - Resultados: python -c \"import scan_engine; import json; r = scan_engine.fetch_results(200); print(json.dumps(r[:5], indent=2))\"")
print()
print(f"📁 Resultados se guardan en: data/sim_scan_results.jsonl")
