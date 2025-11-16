#!/usr/bin/env python3
"""Open market positions on the top-N most profitable pairs using binance_real_trading.
This script uses local Flask API `/api/pnl_history?top=N` to select pairs.
It reads `trading_config.TRADE_SIZE` and `trading_config.LEVERAGE` to compute quantity.

Usage: python scripts/open_real_top.py
"""
import requests
import time
import json
import math
import os

# local imports
import binance_client
import binance_real_trading
import trading_config

API_URL = os.environ.get('LOCAL_API_URL', 'http://127.0.0.1:5000')
TOP_N = 5

def get_top_pairs(n=TOP_N):
    url = f"{API_URL}/api/pnl_history?top={n}"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        j = r.json()
        pairs = j.get('pairs') or []
        return pairs[:n]
    except Exception as e:
        print(f"Error fetching top pairs: {e}")
        return []


def get_price(client, symbol):
    try:
        # use futures symbol ticker
        res = client.futures_symbol_ticker(symbol=symbol)
        price = float(res.get('price') or res.get('lastPrice') or 0)
        return price
    except Exception as e:
        print(f"Error fetching price for {symbol}: {e}")
        return None


def quantize_qty(qty, step=0.000001):
    # quantize to the asset step size (step is a decimal like 0.001)
    try:
        s = float(step)
        if s <= 0:
            return round(qty, 8)
        q = math.floor(qty / s) * s
        # avoid zero
        if q <= 0:
            return round(qty, 8)
        # determine decimals from step
        decimals = max(0, int(round(-math.log10(s))) ) if s < 1 else 0
        return round(q, decimals)
    except Exception:
        return round(qty, 8)


def get_symbol_step(client, symbol):
    """Return the lot step size (quantity increment) for a futures symbol."""
    try:
        info = client.futures_exchange_info()
        syms = info.get('symbols') or []
        for s in syms:
            if s.get('symbol') == symbol:
                for f in s.get('filters', []):
                    if f.get('filterType') == 'LOT_SIZE':
                        step = f.get('stepSize') or f.get('tickSize')
                        try:
                            return float(step)
                        except Exception:
                            return 0.000001
        return 0.000001
    except Exception as e:
        print(f"Error fetching exchange info for step size: {e}")
        return 0.000001


def get_symbol_price_tick_and_min_notional(client, symbol):
    """Return (tickSize, minNotional) for a futures symbol."""
    try:
        info = client.futures_exchange_info()
        syms = info.get('symbols') or []
        for s in syms:
            if s.get('symbol') == symbol:
                tick = None
                min_notional = None
                for f in s.get('filters', []):
                    if f.get('filterType') == 'PRICE_FILTER':
                        tick = f.get('tickSize')
                    if f.get('filterType') == 'MIN_NOTIONAL':
                        min_notional = f.get('minNotional') or f.get('notional')
                try:
                    return (float(tick) if tick else None, float(min_notional) if min_notional else None)
                except Exception:
                    return (tick, min_notional)
    except Exception as e:
        print(f"Error fetching exchange info for symbol: {e}")
    return (None, None)


def quantize_price(price, tick=0.000001):
    try:
        t = float(tick)
        if t <= 0:
            return round(price, 8)
        import math
        decimals = max(0, int(round(-math.log10(t)))) if t < 1 else 0
        factor = 10 ** decimals
        q = math.floor(price * factor) / factor
        return round(q, decimals)
    except Exception:
        return round(price, 8)


def main():
    pairs = get_top_pairs(TOP_N)
    if not pairs:
        print('No pairs returned. Exiting.')
        return

    client = binance_client.get_client()

    trade_size = float(getattr(trading_config, 'TRADE_SIZE', 0.20))
    leverage = int(getattr(trading_config, 'LEVERAGE', 50))
    tp_percent = float(os.environ.get('TP_PERCENT') or getattr(binance_real_trading, 'TRADE_CONFIG', {}).get('take_profit_percent', 10))
    sl_percent = float(os.environ.get('SL_PERCENT') or getattr(binance_real_trading, 'TRADE_CONFIG', {}).get('stop_loss_percent', 5))

    print(f"Will open top {len(pairs)} pairs using trade_size=${trade_size}, leverage={leverage}x, TP={tp_percent}%, SL={sl_percent}%\n")

    for p in pairs:
        symbol = p.get('symbol')
        pnl = float(p.get('pnl', 0) or 0)
        if not symbol:
            continue
        try:
            price = get_price(client, symbol)
            if not price or price <= 0:
                print(f"Skipping {symbol}: couldn't fetch price")
                continue

            # compute notional USD = trade_size * leverage
            notional = trade_size * leverage
            qty = notional / price
            step = get_symbol_step(client, symbol)
            qty = quantize_qty(qty, step=step)

            # fetch price tick and minNotional to validate orders
            tick, min_notional = get_symbol_price_tick_and_min_notional(client, symbol)
            if min_notional:
                notional_actual = price * qty
                if notional_actual < min_notional:
                    print(f"Skipping {symbol}: notional ${notional_actual:.4f} below minNotional ${min_notional}")
                    continue

            # choose side: BUY if historical pnl >= 0 else SELL
            side = 'BUY' if pnl >= 0 else 'SELL'

            print(f"Placing {side} {symbol}: price={price:.6f}, notional=${notional:.2f}, qty={qty}")

            res = binance_real_trading.place_order_with_stops(
                symbol=symbol,
                side=side,
                quantity=qty,
                entry_price=price,
                tp_percent=tp_percent,
                sl_percent=sl_percent
            )

            print(json.dumps({'symbol': symbol, 'side': side, 'price': price, 'qty': qty, 'result': res}, default=str, indent=2))

            # small throttle between orders
            time.sleep(1)

        except Exception as e:
            print(f"Error placing order for {symbol}: {e}")

if __name__ == '__main__':
    main()
