"""
CLI script to run backtest across symbols using a user strategy module.
Usage examples:
    python simulate_strategy.py --symbols BTCUSDT,ETHUSDT --interval 1h --limit 500

By default it imports `user_strategy_example.py` which exposes `generate_signals(ohlcv)`.
"""
import argparse
import importlib
import json
import os
from strategy_runner import fetch_ohlcv, run_backtest_from_signals, run_backtest_with_atr_exits
import binance_client


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--symbols', type=str, required=False, default='BTCUSDT',
                        help='Comma-separated symbols to test')
    parser.add_argument('--interval', type=str, default='1h')
    parser.add_argument('--limit', type=int, default=500)
    parser.add_argument('--strategy', type=str, default='user_strategy_example',
                        help='Python module name with generate_signals(ohlcv)')
    parser.add_argument('--out', type=str, default='simulation_results.json')
    parser.add_argument('--use-atr-exits', action='store_true', help='Use ATR-based stop/take exits')
    parser.add_argument('--atr-stop-mult', type=float, default=1.5)
    parser.add_argument('--atr-take-mult', type=float, default=3.0)
    parser.add_argument('--position-size-pct', type=float, default=0.01, help='Fraction of equity to use per trade (e.g., 0.01=1%)')
    args = parser.parse_args()

    # import strategy
    strategy = importlib.import_module(args.strategy)
    client = binance_client.get_client()

    symbols = [s.strip().upper() for s in args.symbols.split(',') if s.strip()]
    results = {}
    for sym in symbols:
        print(f'Fetching {sym} {args.interval} ...')
        ohlcv = fetch_ohlcv(client, sym, interval=args.interval, limit=args.limit)
        if not ohlcv:
            print('No data for', sym)
            results[sym] = {'error': 'no_data'}
            continue
        sig_res = strategy.generate_signals(ohlcv)
        signals = sig_res.get('signals') if isinstance(sig_res, dict) else sig_res
        atr_series = sig_res.get('atr') if isinstance(sig_res, dict) else None
        if args.use_atr_exits:
            res = run_backtest_with_atr_exits(ohlcv, signals, atr_series or [],
                                             atr_stop_mult=args.atr_stop_mult, atr_take_mult=args.atr_take_mult,
                                             initial_balance=1000.0, position_size_pct=args.position_size_pct)
        else:
            res = run_backtest_from_signals(ohlcv, signals)
        results[sym] = res
        print(f"{sym}: trades={res['trades_count']} total_pnl={res['total_pnl']:.2f} final_bal={res['final_balance']:.2f}")

    # save results
    outpath = os.path.join(os.path.dirname(__file__), args.out)
    with open(outpath, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print('Saved results to', outpath)

if __name__ == '__main__':
    main()
