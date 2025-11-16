#!/usr/bin/env python3
import scan_engine
import os
import json

# Check scan state
st = scan_engine.get_state()
print(f"\n{'='*60}")
print(f"ESTADO DEL SCAN COMPLETO")
print(f"{'='*60}")
print(f"Running: {st.get('running')}")
print(f"Completadas: {st.get('completed')} / {st.get('total_tasks')}")
print(f"Progreso: {st.get('progress')*100:.1f}%")
print(f"Iniciado: {st.get('started_at')}")

# Check accumulated results
rf = os.path.join('data', 'sim_scan_results.jsonl')
if os.path.exists(rf):
    lines = len(open(rf, encoding='utf-8', errors='ignore').readlines())
    print(f"\nResultados en JSONL: {lines} líneas")
else:
    print(f"\nResultados en JSONL: archivo no existe aún")

# Check reports
report_file = os.path.join('data', 'reports', 'pair_progress.json')
if os.path.exists(report_file):
    try:
        with open(report_file, 'r', encoding='utf-8', errors='ignore') as f:
            data = json.load(f)
            pairs_count = len(data.get('pairs', {}))
            print(f"Pares en reporte: {pairs_count}")
    except:
        print(f"Reporte existe pero no es legible")
else:
    print(f"Reporte: no existe aún")

print(f"\n{'='*60}")
print("ℹ️  Si los números son bajos, el scan está empezando.")
print("⏳ Espera 2-3 minutos para que se llene el dashboard")
print("{'='*60}\n")
