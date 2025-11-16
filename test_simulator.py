#!/usr/bin/env python3
"""
Final test script - Verify complete simulator setup
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import sim_engine
import requests
import time

def test_simulator_state():
    """Test simulator state."""
    print("\n✅ Test 1: Simulator State")
    state = sim_engine.load_state()
    print(f"   Equity: ${state.get('equity', 0):.4f}")
    print(f"   Initial: ${state.get('initial_equity', 0):.4f}")
    print(f"   Positions: {len(state.get('positions', {}))}")
    print(f"   Trades: {len(state.get('trades', []))}")
    print(f"   Leverage: {state.get('leverage', 0)}x")
    return True

def test_api_endpoints():
    """Test Flask API endpoints."""
    print("\n✅ Test 2: API Endpoints")
    try:
        # sim_positions
        r = requests.get('http://127.0.0.1:5000/api/sim_positions', timeout=5)
        if r.status_code == 200:
            data = r.json()
            print(f"   /api/sim_positions: ✅ (equity=${data.get('equity', 0):.4f})")
        else:
            print(f"   /api/sim_positions: ❌ ({r.status_code})")
            return False
        
        # pnl_history
        r = requests.get('http://127.0.0.1:5000/api/pnl_history?top=10', timeout=5)
        if r.status_code == 200:
            data = r.json()
            pairs = len(data.get('pairs', []))
            print(f"   /api/pnl_history: ✅ ({pairs} pairs)")
        else:
            print(f"   /api/pnl_history: ❌ ({r.status_code})")
            return False
        
        # dashboard
        r = requests.get('http://127.0.0.1:5000/dashboard_definitivo', timeout=5)
        if r.status_code == 200:
            print(f"   /dashboard_definitivo: ✅")
        else:
            print(f"   /dashboard_definitivo: ❌ ({r.status_code})")
            return False
        
        return True
        
    except Exception as e:
        print(f"   ❌ API Error: {e}")
        return False

def test_position_opening():
    """Test opening a position."""
    print("\n✅ Test 3: Position Opening")
    try:
        state = sim_engine.load_state()
        initial_count = len(state.get('positions', {}))
        
        payload = {
            'symbol': 'ADAUSDT',
            'action': 'buy',
            'price': 1.0,
        }
        
        result = sim_engine.apply_alert(payload)
        
        state = sim_engine.load_state()
        final_count = len(state.get('positions', {}))
        
        if final_count > initial_count:
            print(f"   Position opened: ✅")
            print(f"   Total positions: {final_count}")
            return True
        else:
            print(f"   Position not opened: ❌")
            return False
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def main():
    print("\n" + "="*70)
    print("  🧪 SIMULATOR VERIFICATION TEST")
    print("="*70)
    
    results = []
    
    # Test 1: Simulator state
    results.append(("Simulator State", test_simulator_state()))
    
    # Test 2: API endpoints
    results.append(("API Endpoints", test_api_endpoints()))
    
    # Test 3: Position opening
    results.append(("Position Opening", test_position_opening()))
    
    # Summary
    print("\n" + "="*70)
    print("  📊 TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {name}")
    
    print(f"\n  Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All systems operational!")
        print("\n📈 Simulator Setup:")
        state = sim_engine.load_state()
        print(f"   • Equity: ${state.get('equity', 0):.4f}")
        print(f"   • Positions: {len(state.get('positions', {}))}")
        print(f"   • Leverage: {state.get('leverage', 0)}x")
        print(f"   • Dashboard: http://127.0.0.1:5000/dashboard_definitivo")
        return True
    else:
        print("\n⚠️  Some tests failed. Check configuration.")
        return False

if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
