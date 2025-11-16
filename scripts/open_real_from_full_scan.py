#!/usr/bin/env python3
"""Run full scan across symbols/timeframes, pick most profitable symbols
that can be opened with $0.20 margin (or env VAR MARGIN_USD) at maximum allowed
leverage, and open real market positions using `binance_real_trading.place_order_with_stops`.

Usage: python scripts/open_real_from_full_scan.py
Env variables:
 - TOP_N: number of top symbols to open (default 10)
 - MARGIN_USD: margin per-position in USD (default 0.20)
 - TIMEFRAMES: comma-separated timeframes to scan (default 1m,5m,15m,1h,4h,1d)
"""
import os
import time
import json
from collections import defaultdict

import scan_engine
import binance_client
import binance_real_trading


TOP_N = int(os.environ.get('TOP_N', '10'))
MARGIN_USD = float(os.environ.get('MARGIN_USD', '0.20'))
TIMEFRAMES = os.environ.get('TIMEFRAMES', '1m,5m,15m,1h,4h,1d').split(',')


def start_scan_and_wait(timeframes):
    print('Starting full scan (background thread)')
    client = binance_client.get_client()
    # collect symbols
    try:
        info = client.futures_exchange_info()
        syms = [s['symbol'] for s in info.get('symbols', []) if s.get('symbol','').endswith('USDT')]
    except Exception:
        syms = []

    # kick off scan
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
        'throttle_sec': 0.2,
        'max_symbols': None,
        'max_workers': 6,
        'cache_ttl': 600
    }

    res = scan_engine.start_scan(**params)
    print('scan_engine.start_scan ->', res)

    # wait until done
    while True:
        st = scan_engine.get_state()
        running = st.get('running')
        completed = st.get('completed')
        total = st.get('total_tasks')
        print(f"Scan progress: {completed}/{total} (running={running})")
        if not running:
            break
        time.sleep(5)

    print('Scan finished, fetching results...')
    results = scan_engine.fetch_results(last_n=100000)
    return results


def aggregate_by_symbol(results):
    agg = defaultdict(float)
    counts = defaultdict(int)
    for r in results:
        sym = r.get('symbol')
        if not sym:
            continue
        res = r.get('result')
        if not res:
            continue
        bt = res
        # backtest summary may be nested
        total_pnl = 0.0
        try:
            total_pnl = float(bt.get('total_pnl') or bt.get('final_balance', 0) - bt.get('initial_balance', 0))
        except Exception:
            # try nested
            try:
                total_pnl = float(bt.get('result', {}).get('total_pnl', 0))
            except Exception:
                total_pnl = 0.0

        agg[sym] += total_pnl
        counts[sym] += 1

    # produce sorted list of tuples (symbol, score, count)
    out = []
    for s, score in agg.items():
        out.append((s, score, counts.get(s, 0)))
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def symbol_filters(client, symbol):
    """Return (tick, step, min_notional) for symbol or (None, None, None)"""
    try:
        info = client.futures_exchange_info()
        for s in info.get('symbols', []):
            if s.get('symbol') == symbol:
                tick = None
                step = None
                min_notional = None
                for f in s.get('filters', []):
                    if f.get('filterType') == 'PRICE_FILTER':
                        tick = f.get('tickSize')
                    if f.get('filterType') == 'LOT_SIZE':
                        step = f.get('stepSize')
                    if f.get('filterType') == 'MIN_NOTIONAL':
                        min_notional = f.get('minNotional') or f.get('notional')
                try:
                    return (float(tick) if tick else None, float(step) if step else None, float(min_notional) if min_notional else None)
                except Exception:
                    return (tick, step, min_notional)
    except Exception:
        pass
    return (None, None, None)


def get_max_allowed_leverage(symbol):
    try:
        res = binance_real_trading.make_binance_request('GET', '/fapi/v1/leverageBracket', {})
        if res.get('status') == 'ok':
            for item in res.get('data', []):
                if item.get('symbol') == symbol:
                    br = item.get('brackets') or []
                    if br:
                        return max(int(b.get('initialLeverage', 1)) for b in br)
    except Exception:
        pass
    # fallback to configured global
    return int(binance_real_trading.TRADE_CONFIG.get('leverage', 50))


def quantize_qty(qty, step):
    import math
    try:
        s = float(step)
        if s <= 0:
            return round(qty, 8)
        q = math.floor(qty / s) * s
        decimals = max(0, int(round(-math.log10(s)))) if s < 1 else 0
        return round(q, decimals)
    except Exception:
        return round(qty, 8)


def main():
    results = start_scan_and_wait(TIMEFRAMES)
    agg = aggregate_by_symbol(results)

    print(f'Aggregated {len(agg)} symbols. Showing top {TOP_N}')
    top = agg[:TOP_N * 5]

    client = binance_client.get_client()
    acct_avail = binance_real_trading.get_available_margin() or 0.0
    print(f'Account available margin (estimate): ${acct_avail:.4f}')

    opened = []
    for sym, score, cnt in top:
        if len(opened) >= TOP_N:
            break
        try:
            # determine leverage allowed
            max_lev = get_max_allowed_leverage(sym)
            # use maximum allowed
            lev = int(max_lev)

            # compute notional from user margin
            notional = MARGIN_USD * lev

            # fetch symbol filters
            tick, step, min_not = symbol_filters(client, sym)

            # fetch price
            try:
                t = client.futures_symbol_ticker(symbol=sym)
                price = float(t.get('price') or t.get('lastPrice') or 0)
            except Exception:
                price = None

            if not price or price <= 0:
                print(f'Skipping {sym}: could not fetch price')
                continue

            qty = notional / price
            if step:
                qty = quantize_qty(qty, step)

            # check min notional
            if min_not and (price * qty) < float(min_not):
                print(f'Skipping {sym}: notional ${price*qty:.4f} < min_notional ${min_not}')
                continue

            # check account can provide the margin requested
            if acct_avail < MARGIN_USD:
                print(f"Insufficient account available margin ${acct_avail:.4f} < required ${MARGIN_USD}")
                break

            side = 'BUY' if score >= 0 else 'SELL'
            print(f"Opening {side} {sym}: score={score:.4f}, price={price:.6f}, qty={qty}, lev={lev}")

            res = binance_real_trading.place_order_with_stops(
                symbol=sym,
                side=side,
                quantity=qty,
                entry_price=price,
                tp_percent=binance_real_trading.TRADE_CONFIG.get('take_profit_percent', 10),
                sl_percent=binance_real_trading.TRADE_CONFIG.get('stop_loss_percent', 5)
            )

            print('Order result:', res)
            opened.append({'symbol': sym, 'score': score, 'qty': qty, 'price': price, 'lev': lev, 'result': res})

            # small sleep between orders
            time.sleep(1)

        except Exception as e:
            print(f'Error handling {sym}: {e}')

    # persist opened list
    try:
        with open('data/opened_from_scan.json', 'w', encoding='utf-8') as f:
            json.dump(opened, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

    print('Done. Opened', len(opened), 'positions. See data/opened_from_scan.json')


if __name__ == '__main__':
    main()
