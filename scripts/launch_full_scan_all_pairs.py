#!/usr/bin/env python3
"""Launch a full scan across all tradable symbols and multiple timeframes.

This script is a thin wrapper around `scan_engine.start_scan`.
Use `--max_symbols` for a quick run during development.
"""
import argparse
import os
import time

import sys
import os
# ensure repo root is on sys.path
ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, ROOT)

import binance_client
import scan_engine


def main():
    parser = argparse.ArgumentParser(description='Launch full scan across all tradable symbols')
    parser.add_argument('--timeframes', '-t', default='1m,5m,15m,1h,4h,1d', help='Comma-separated timeframes')
    parser.add_argument('--limit', '-l', type=int, default=500, help='Klines limit per fetch')
    parser.add_argument('--max_symbols', type=int, default=None, help='Limit number of symbols (for dev)')
    parser.add_argument('--throttle_sec', type=float, default=0.5, help='Per-task throttle seconds')
    parser.add_argument('--use_atr_exits', action='store_true', help='Use ATR exits in backtest')
    parser.add_argument('--position_size_pct', type=float, default=0.01, help='Position size pct for backtest')
    parser.add_argument('--cache_ttl', type=int, default=3600, help='Klines cache TTL seconds')
    args = parser.parse_args()

    tfs = [t.strip() for t in args.timeframes.split(',') if t.strip()]

    client = binance_client.get_client()
    try:
        symbols = binance_client.get_tradable_symbols(client, quote_asset='USDT')
    except Exception:
        symbols = []

    if args.max_symbols:
        symbols = symbols[:args.max_symbols]

    print(f"Starting scan for {len(symbols)} symbols x {len(tfs)} timeframes")

    res = scan_engine.start_scan(
        symbols=symbols,
        timeframes=tfs,
        strategy_module_name='strategy_weighted',
        limit=args.limit,
        use_atr_exits=args.use_atr_exits,
        position_size_pct=args.position_size_pct,
        throttle_sec=args.throttle_sec,
        cache_ttl=args.cache_ttl,
        max_symbols=args.max_symbols,
        max_workers=4
    )

    print('Scan started:', res)
    print('Use scan_engine.get_state() to inspect progress, or check data/sim_scan_results.jsonl')


if __name__ == '__main__':
    main()
