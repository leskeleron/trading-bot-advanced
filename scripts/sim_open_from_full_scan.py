#!/usr/bin/env python3
"""Run full scan and open simulated (fake-money) positions for all symbols.

This script uses `scan_engine` to run the mega-scan (all TFs), aggregates symbols,
then uses `sim_engine.apply_alert` to open simulated positions according to scan score.

Env vars:
 - SIM_EQUITY: starting equity for simulator (default 100.0)
 - SIM_LEVERAGE: leverage to use in simulator (default 50)
 - MARGIN_USD: simulated margin per position (default 0.20)
 - TIMEFRAMES: comma separated TFs to scan (default 1m,5m,15m,1h,4h,1d)
"""
import os
import time
from collections import defaultdict

import scan_engine
import sim_engine
import binance_client


SIM_EQUITY = float(os.environ.get('SIM_EQUITY', '100.0'))
SIM_LEVERAGE = int(os.environ.get('SIM_LEVERAGE', '50'))
MARGIN_USD = float(os.environ.get('MARGIN_USD', '0.20'))
TIMEFRAMES = os.environ.get('TIMEFRAMES', '1m,5m,15m,1h,4h,1d').split(',')


def start_scan_and_wait(timeframes):
    print('Starting full scan (background thread) for simulator)')
    client = binance_client.get_client()
    try:
        info = client.futures_exchange_info()
        syms = [s['symbol'] for s in info.get('symbols', []) if s.get('symbol','').endswith('USDT')]
    except Exception:
        syms = []

    params = {
        'symbols': syms,
        'timeframes': timeframes,
        'strategy_module_name': 'strategy_weighted',
        'interval': '1h',
        'limit': 500,
        'use_atr_exits': True,
        'position_size_pct': 0.01,
        'atr_stop_mult': 1.5,
        'atr_take_mult': 3.0,
        'leverage': 1.0,
        'throttle_sec': 0.1,
        'max_symbols': None,
        'max_workers': 6,
        'cache_ttl': 600
    }

    res = scan_engine.start_scan(**params)
    print('scan_engine.start_scan ->', res)

    while True:
        st = scan_engine.get_state()
        running = st.get('running')
        completed = st.get('completed')
        total = st.get('total_tasks')
        print(f"Scan progress: {completed}/{total} (running={running})")
        if not running:
            break
        time.sleep(3)

    print('Scan finished, fetching results...')
    results = scan_engine.fetch_results(last_n=100000)
    return results


def aggregate_scores(results):
    agg = defaultdict(float)
    counts = defaultdict(int)
    for r in results:
        sym = r.get('symbol')
        if not sym:
            continue
        res = r.get('result')
        if not res:
            continue
        # try to read total_pnl
        total_pnl = None
        try:
            total_pnl = float(res.get('total_pnl'))
        except Exception:
            try:
                total_pnl = float(res.get('final_balance', 0) - res.get('initial_balance', 0))
            except Exception:
                total_pnl = 0.0
        agg[sym] += (total_pnl or 0.0)
        counts[sym] += 1
    out = []
    for s, score in agg.items():
        out.append((s, score, counts.get(s, 0)))
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def simulate_open_all(agg_list):
    # configure sim state
    pos_pct = (MARGIN_USD / SIM_EQUITY) if SIM_EQUITY > 0 else 0.001
    st = sim_engine.reset_state(equity=SIM_EQUITY)
    # mutate state to desired leverage and position_size_pct
    s = sim_engine.load_state()
    s['leverage'] = SIM_LEVERAGE
    s['position_size_pct'] = float(pos_pct)
    sim_engine.save_state(s)
    print(f"Simulator configured: equity={SIM_EQUITY}, leverage={SIM_LEVERAGE}, position_size_pct={pos_pct:.6f}")

    client = binance_client.get_client()
    opened = []
    for sym, score, cnt in agg_list:
        try:
            # determine side
            side = 'buy' if score >= 0 else 'sell'
            # try to fetch price
            price = None
            try:
                t = client.futures_symbol_ticker(symbol=sym)
                if isinstance(t, dict):
                    price = float(t.get('price') or t.get('lastPrice') or 0)
            except Exception:
                price = None

            payload = {'symbol': sym, 'action': side}
            if price:
                payload['price'] = price

            res = sim_engine.apply_alert(payload)
            opened.append({'symbol': sym, 'side': side, 'price': price, 'result': res})
            print(f"Sim open {sym} {side} -> {res.get('event') or res}")
            time.sleep(0.05)
        except Exception as e:
            print('Error simulating', sym, e)
    # persist
    try:
        import json
        with open('data/sim_opened_from_scan.json', 'w', encoding='utf-8') as f:
            json.dump(opened, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    print('Simulation complete. Opened simulated positions:', len(opened))


def main():
    results = start_scan_and_wait(TIMEFRAMES)
    agg = aggregate_scores(results)
    print(f'Aggregated {len(agg)} symbols. Simulating open for all...')
    simulate_open_all(agg)


if __name__ == '__main__':
    main()
