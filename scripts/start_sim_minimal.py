#!/usr/bin/env python3
"""
Start simulator with minimal capital ($1 USD) and open 2 top positions.
Grows dynamically by adding more pairs as capital increases.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import sim_engine
import json
from datetime import datetime

INITIAL_CAPITAL = 1.0
INITIAL_POSITIONS = 2
LEVERAGE = 50
FEE_RATE = 0.0004

# Top profitable symbols
TOP_SYMBOLS = [
    'ETHUSDT', 'BTCUSDT', 'BNBUSDT', 'SOLUSDT', 'ADAUSDT',
    'XRPUSDT', 'DOGEUSDT', 'POLKAUSDT', 'LINKUSDT', 'MATICUSDT',
    'AVAXUSDT', 'UNIUSDT', 'ATOMUSDT', 'FTMUSDT', 'LTCUSDT'
]

def open_position(symbol, equity, leverage):
    """Open position with 80% of equity as margin at max leverage."""
    try:
        import binance_client
        client = binance_client.get_client()
        ticker = client.futures_symbol_ticker(symbol=symbol)
        price = float(ticker.get('price', 0))
        
        if price <= 0:
            print(f"  ❌ {symbol}: No price")
            return False
        
        notional = equity * 0.8 * leverage
        size = notional / price
        
        payload = {
            'symbol': symbol,
            'action': 'buy',
            'price': price,
        }
        
        result = sim_engine.apply_alert(payload)
        
        if result and 'error' not in result:
            print(f"  ✅ {symbol}: ${notional:.2f} @ {leverage}x, size={size:.4f}")
            return True
        else:
            print(f"  ❌ {symbol}: Failed - {result}")
            return False
            
    except Exception as e:
        print(f"  ❌ {symbol}: {e}")
        return False

def main():
    print("\n" + "="*70)
    print("  🚀 SIMULATOR START - Minimal Capital ($1) with Dynamic Growth")
    print("="*70)
    
    # Reset with $1
    print(f"\n💰 Initializing with ${INITIAL_CAPITAL} USD...")
    state = sim_engine.reset_state(equity=INITIAL_CAPITAL)
    state['leverage'] = LEVERAGE
    state['fee_rate'] = FEE_RATE
    state['position_size_pct'] = 0.8
    sim_engine.save_state(state)
    
    print(f"   Initial Capital: ${INITIAL_CAPITAL:.2f}")
    print(f"   Leverage: {LEVERAGE}x")
    print(f"   Fee Rate: {FEE_RATE*100:.2f}%")
    
    # Open top positions
    print(f"\n📍 Opening {INITIAL_POSITIONS} positions from top symbols...")
    opened = 0
    
    for symbol in TOP_SYMBOLS:
        if opened >= INITIAL_POSITIONS:
            break
        if open_position(symbol, INITIAL_CAPITAL, LEVERAGE):
            opened += 1
    
    if opened == 0:
        print("\n❌ Failed to open any positions!")
        return False
    
    # Show final state
    state = sim_engine.load_state()
    print(f"\n✅ Simulator ready!")
    print(f"   Positions Opened: {opened}")
    print(f"   Current Equity: ${state['equity']:.4f}")
    print(f"   Active Symbols: {list(state['positions'].keys())}")
    
    # Dynamic growth strategy
    print(f"\n📈 Growth Strategy:")
    print(f"   $1.00  → 2 positions")
    print(f"   $2.00  → 4 positions")
    print(f"   $5.00  → 8 positions")
    print(f"   $10.00 → 16 positions")
    print(f"   Uses: 80% margin × 50x leverage per symbol")
    
    print(f"\n🌐 Dashboard: http://127.0.0.1:5000/dashboard_definitivo")
    print("="*70 + "\n")
    
    return True

if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
