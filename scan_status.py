#!/usr/bin/env python3
"""
Mega-Scan Instructions & Status Check

Este script verifica el estado del mega-scan lanzado.
Usa los comandos de abajo en otras terminales para monitorear en tiempo real.
"""
import sys
import os
sys.path.insert(0, os.getcwd())

import scan_engine

state = scan_engine.get_state()
running = state.get('running')
started = state.get('started_at')
completed = state.get('completed')
total = state.get('total_tasks')

print("=" * 100)
print("MEGA-SCAN: ESTADO ACTUAL")
print("=" * 100)
print()
print(f"Estado:              {'🟢 CORRIENDO' if running else '🔴 DETENIDO'}")
print(f"Iniciado:            {started}")
print(f"Completados:         {completed}/{total}")
if total > 0:
    print(f"Progreso:            {(completed/total)*100:.1f}%")
print()

if running:
    print("📝 COMANDOS PARA MONITOREAR EN OTRAS TERMINALES:")
    print()
    print("1. Monitor en tiempo real (actualiza cada 5 segundos):")
    print("   python .\\monitor_scan.py")
    print()
    print("2. Verificar estado actual:")
    print("   python -c \"import scan_engine; import json; s = scan_engine.get_state(); print(f'Progreso: {s[\\\"completed\\\"]}/{s[\\\"total_tasks\\\"]} ({s[\\\"progress\\\"]*100:.1f}%)')\"")
    print()
    print("3. Ver últimos 10 resultados:")
    print("   python -c \"import scan_engine; import json; r = scan_engine.fetch_results(10); print('\\n'.join([f\\\"{x['symbol']} {x['timeframe']}: PnL={x.get('result',{}).get('total_pnl','err')}\\\" for x in r[-10:]]))\"")
    print()
    print("4. Detener el scan (si es necesario):")
    print("   python -c \"import scan_engine; scan_engine.stop_scan(); print('Scan detenido')\"")
    print()
else:
    print("⏸️  El scan no está corriendo en este momento.")
    print()
    print("📊 Para analizar resultados cuando termine:")
    print("   python .\\analyze_scan_results.py")
    print()

print("=" * 100)
print()
print("📁 Ubicación de resultados:")
print("   data/sim_scan_results.jsonl  (todos los resultados línea a línea)")
print("   data/klines_cache/            (cache de klines para evitar re-descargas)")
print()
print("🌐 Con Flask corriendo, visualizar en el dashboard:")
print("   http://127.0.0.1:5000/dashboard_detailed")
print("   → Sección 'Scan Live' (panel inferior)")
print()
