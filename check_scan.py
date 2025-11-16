import requests

print("\n=== VERIFICACIÓN DE SCAN ===\n")

# Check status
r = requests.get('http://127.0.0.1:5000/api/scan_status')
s = r.json()['scan_state']
progress = 100 * s['completed'] / max(1, s['total_tasks'])

print(f"✓ SCAN CORRIENDO: {s['running']}")
print(f"✓ Progreso: {s['completed']}/{s['total_tasks']} ({progress:.1f}%)")
print()

# Get results
r2 = requests.get('http://127.0.0.1:5000/api/scan_summary?last=20')
items = r2.json()['summary']

print("TOP 20 RENTABLES HASTA AHORA:\n")
print("Rank | Símbolo      | TF    | PnL ($)      | Trades | Winrate")
print("-" * 65)
for i, s in enumerate(items[:20], 1):
    symbol = s.get('symbol', 'N/A')
    tf = s.get('timeframe', 'N/A')
    pnl = s.get('total_pnl') or 0
    trades = s.get('trades') or 0
    wr = s.get('winrate') or 0
    print(f" {i:2} | {symbol:12} | {tf:5} | ${pnl:10.2f} | {trades:3} | {wr:5.1f}%")

print("\n▶ El navegador debería mostrar AUTOMÁTICAMENTE estos resultados")
print("▶ En la sección 'Escaneo Masivo' del dashboard\n")
