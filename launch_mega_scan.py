#!/usr/bin/env python3
"""
Launch a massive scan across all USDT pairs and all timeframes.
This script sends a POST request to /api/sim_bulk_run with start_scan=true.
"""
import requests
import json
import sys

BASE_URL = "http://127.0.0.1:5000"

payload = {
    "symbols": "",  # empty => fetch all USDT pairs from Binance
    "start_scan": True,
    "timeframes": ["1m", "5m", "15m", "1h", "4h", "1d"],
    "strategy": "strategy_weighted",
    "use_atr_exits": True,
    "position_size_pct": 0.01,
    "atr_stop_mult": 1.5,
    "atr_take_mult": 3.0,
    "throttle_sec": 0.5,
    "max_workers": 6
}

print("=" * 80)
print("MEGA-SCAN: Todos los pares USDT × Todas las temporalidades")
print("=" * 80)
print(f"Payload: {json.dumps(payload, indent=2)}")
print()

try:
    print("📡 Enviando solicitud de escaneo...")
    response = requests.post(f"{BASE_URL}/api/sim_bulk_run", json=payload, timeout=30)
    response.raise_for_status()
    result = response.json()
    print(f"✅ Respuesta: {json.dumps(result, indent=2)}")
    
    if result.get("status") == "ok" or result.get("started_at"):
        print()
        print("🚀 Scan LANZADO CORRECTAMENTE")
        print()
        print("Monitorear progreso con:")
        print(f"  GET  {BASE_URL}/api/scan_status")
        print()
        print("Ver resultados (últimos 200):")
        print(f"  GET  {BASE_URL}/api/scan_results?last=200")
        print()
        print("Resumen ordenado por PnL:")
        print(f"  GET  {BASE_URL}/api/scan_summary?last=500")
        print()
        print("Detener el scan (si es necesario):")
        print(f"  POST {BASE_URL}/api/stop_scan")
    else:
        print(f"⚠️  Respuesta inesperada: {result}")
        sys.exit(1)
        
except requests.exceptions.ConnectionError:
    print(f"❌ Error: No se puede conectar a {BASE_URL}")
    print("   ¿Está Flask corriendo? (python app.py)")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)
