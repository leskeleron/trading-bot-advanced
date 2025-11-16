"""
Real Demo Mode: $2 USD configuration with top-performing pairs
"""

import json
import os
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

TOP_PAIRS = [
    'THETAUSDT',
    'ATOMUSDT',
    'XTZUSDT',
    'CRVUSDT',
    'BLZUSDT',
    'DOGEUSDT',
    'ADAUSDT',
    'LTCUSDT',
    'LINKUSDT',
    'UNIUSDT',
]

PRESETS = {
    'safe': {
        'name': 'DEMO SAFE',
        'capital': 0.20,
        'leverage': 5,
        'position_size_pct': 10.0,
        'pairs': TOP_PAIRS[:3],
    },
    'moderate': {
        'name': 'DEMO MODERATE',
        'capital': 0.20,
        'leverage': 10,
        'position_size_pct': 10.0,
        'pairs': TOP_PAIRS[:5],
    },
    'aggressive': {
        'name': 'DEMO AGGRESSIVE',
        'capital': 0.20,
        'leverage': 20,
        'position_size_pct': 10.0,
        'pairs': TOP_PAIRS[:10],
    },
}

def get_preset(name='moderate'):
    return PRESETS.get(name, PRESETS['moderate'])

║     └─ Máx ganancia/pérdida por 10% movimiento: $0.08       ║
║                                                                ║
║  2. DEMO MODERATE                                             ║
║     └─ Leverage: 5x                                           ║
║     └─ Posición: 1% per trade = $0.02 USD                   ║
║     └─ Real position: $0.10 USD (con 5x leverage)           ║
║     └─ Máx ganancia/pérdida por 10% movimiento: $0.20       ║
║                                                                ║
║  3. DEMO AGGRESSIVE (Alto riesgo/recompensa)                 ║
║     └─ Leverage: 10x                                          ║
║     └─ Posición: 2% per trade = $0.04 USD                   ║
║     └─ Real position: $0.40 USD (con 10x leverage)          ║
║     └─ Máx ganancia/pérdida por 10% movimiento: $0.80       ║
║                                                                ║
╠════════════════════════════════════════════════════════════════╣
║  IMPORTANTE:                                                   ║
║  • Comisión Binance: 0.04% por lado (0.08% round trip)      ║
║  • Posiciones pequeñas = comisión puede ser significativa    ║
║  • ATR dinámico ajusta stops automáticamente                 ║
║  • El simulador respeta tu PineScript 100%                   ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝
"""

if __name__ == '__main__':
    print(REAL_DEMO_INFO)
    print("\nPresets disponibles:")
    for name, info in get_presets_info().items():
        print(f"\n{name.upper()}")
        print(f"  {info['description']}")
        print(f"  Capital: ${info['capital']}")
        print(f"  Leverage: {info['leverage']}x")
        print(f"  Max per trade: ${info['max_position_per_trade']:.4f}")
        print(f"  Pares ({info['pairs_count']}): {', '.join(info['pairs'][:3])}...")
