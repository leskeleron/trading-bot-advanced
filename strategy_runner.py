"""
Simple strategy runner/backtester utilities.
Provides functions to fetch OHLCV data from Binance futures and to run a simple signal-based backtest.

The runner expects a user strategy function with signature:
    def generate_signals(ohlcv):
        # ohlcv is a list of dicts: {ts, open, high, low, close, volume}
        # return a list of signals of same length: 'buy', 'sell', or ''

This file keeps dependencies minimal (no pandas).
"""
"""
Backtest utilities - no external imports required beyond standard builtins used below.
"""


def fetch_ohlcv(client, symbol, interval='1h', start_str=None, end_str=None, limit=1000):
    """Fetch klines from Binance futures via python-binance client.
    Returns list of dicts: {ts, open, high, low, close, volume}
    interval example: '1m','5m','1h','1d'
    start_str and end_str can be timestamps in ms or strings accepted by client.
    """
    try:
        # python-binance futures klines
        # client.futures_klines(symbol=symbol, interval=interval, startTime=..., endTime=..., limit=limit)
        params = {'symbol': symbol, 'interval': interval, 'limit': limit}
        if start_str:
            params['startTime'] = int(start_str)
        if end_str:
            params['endTime'] = int(end_str)
        klines = client.futures_klines(**params)
        out = []
        for k in klines:
            # k: [open_time, open, high, low, close, volume, close_time, ...]
            out.append({
                'ts': int(k[0]),
                'open': float(k[1]),
                'high': float(k[2]),
                'low': float(k[3]),
                'close': float(k[4]),
                'volume': float(k[5])
            })
        return out
    except Exception as e:
        print('fetch_ohlcv error:', e)
        return []


def run_backtest_from_signals(ohlcv, signals, initial_balance=1000.0, position_size_pct=0.1):
    """Run a naive backtest executing market entries at next candle open after signal.
    - ohlcv: list of bars
    - signals: list of 'buy'|'sell'|'' same length as ohlcv
    - position_size_pct: fraction of equity to use per trade (0.1=10%)

    Returns summary dict and list of trades.
    Each trade: {entry_ts, exit_ts, entry_price, exit_price, side, pnl, pnl_percent}
    """
    balance = float(initial_balance)
    equity = balance
    position = None
    trades = []

    for i in range(len(ohlcv)):
        bar = ohlcv[i]
        sig = signals[i] if i < len(signals) else ''

        # Entry on signal: use close price of this bar as executed price (simpler)
        price = bar['close']

        if sig == 'buy' and position is None:
            size = (equity * position_size_pct) / price
            position = {
                'side': 'long',
                'entry_ts': bar['ts'],
                'entry_price': price,
                'size': size
            }
        elif sig == 'sell' and position is None:
            size = (equity * position_size_pct) / price
            position = {
                'side': 'short',
                'entry_ts': bar['ts'],
                'entry_price': price,
                'size': size
            }
        # Close on opposite signal
        elif sig in ('sell', 'buy') and position is not None:
            # close position at current price
            exit_price = price
            side = position['side']
            entry_price = position['entry_price']
            size = position['size']
            if side == 'long':
                pnl = (exit_price - entry_price) * size
            else:
                pnl = (entry_price - exit_price) * size
            pnl_percent = (pnl / equity) * 100.0 if equity != 0 else 0.0
            trades.append({
                'entry_ts': position['entry_ts'],
                'exit_ts': bar['ts'],
                'entry_price': entry_price,
                'exit_price': exit_price,
                'side': side,
                'pnl': pnl,
                'pnl_percent': pnl_percent
            })
            equity += pnl
            position = None

    # If still in position, close at last bar close
    if position is not None:
        exit_price = ohlcv[-1]['close']
        side = position['side']
        entry_price = position['entry_price']
        size = position['size']
        if side == 'long':
            pnl = (exit_price - entry_price) * size
        else:
            pnl = (entry_price - exit_price) * size
        pnl_percent = (pnl / equity) * 100.0 if equity != 0 else 0.0
        trades.append({
            'entry_ts': position['entry_ts'],
            'exit_ts': ohlcv[-1]['ts'],
            'entry_price': entry_price,
            'exit_price': exit_price,
            'side': side,
            'pnl': pnl,
            'pnl_percent': pnl_percent
        })
        equity += pnl
        position = None

    total_pnl = equity - balance
    return {
        'initial_balance': balance,
        'final_balance': equity,
        'total_pnl': total_pnl,
        'trades': trades,
        'trades_count': len(trades)
    }


def run_backtest_with_atr_exits(ohlcv, signals, atr_series, atr_stop_mult=1.5, atr_take_mult=3.0,
                               initial_balance=1000.0, position_size_pct=0.01, leverage=1.0, fee_rate=0.0004):
    """Backtest that opens position on signal at bar close and applies stop/take based on ATR at entry.
    - atr_series: list of ATR values aligned with ohlcv
    - position_size_pct: fraction of equity to allocate (notional fraction before leverage)
    - leverage: multiplier for notional
    - fee_rate: per-side fee percent (e.g., 0.0004 = 0.04%)

    Returns summary dict similar to run_backtest_from_signals but with more detailed trade events.
    """
    balance = float(initial_balance)
    equity = balance
    position = None
    trades = []

    for i in range(len(ohlcv)):
        bar = ohlcv[i]
        sig = signals[i] if i < len(signals) else ''
        price = bar['close']

        # If an open position exists, check intrabar for stop/take using next bar's OHLC
        if position is not None:
            # check current bar high/low for hits
            high = bar['high']
            low = bar['low']
            entry_price = position['entry_price']
            size = position['size']
            side = position['side']
            stop = position.get('stop')
            take = position.get('take')

            hit = None
            hit_price = None
            # for long: stop <= price <= take
            if side == 'long':
                stop_hit = (low <= stop) if stop is not None else False
                take_hit = (high >= take) if take is not None else False
                if stop_hit and take_hit:
                    # decide order by distance from open
                    open_price = bar.get('open', price)
                    dist_stop = abs(open_price - stop)
                    dist_take = abs(take - open_price)
                    if dist_take <= dist_stop:
                        hit = 'take'
                        hit_price = take
                    else:
                        hit = 'stop'
                        hit_price = stop
                elif take_hit:
                    hit = 'take'
                    hit_price = take
                elif stop_hit:
                    hit = 'stop'
                    hit_price = stop
            else:
                # short: stop is above, take is below
                stop_hit = (high >= stop) if stop is not None else False
                take_hit = (low <= take) if take is not None else False
                if stop_hit and take_hit:
                    open_price = bar.get('open', price)
                    dist_stop = abs(stop - open_price)
                    dist_take = abs(open_price - take)
                    if dist_take <= dist_stop:
                        hit = 'take'
                        hit_price = take
                    else:
                        hit = 'stop'
                        hit_price = stop
                elif take_hit:
                    hit = 'take'
                    hit_price = take
                elif stop_hit:
                    hit = 'stop'
                    hit_price = stop

            if hit is not None:
                # compute pnl
                if side == 'long':
                    raw_pnl = (hit_price - entry_price) * size
                else:
                    raw_pnl = (entry_price - hit_price) * size
                fee = abs(hit_price * size) * fee_rate * 2
                pnl_after = raw_pnl - fee
                equity = equity + pnl_after
                trades.append({
                    'entry_ts': position['entry_ts'],
                    'exit_ts': bar['ts'],
                    'entry_price': entry_price,
                    'exit_price': hit_price,
                    'side': side,
                    'pnl': pnl_after,
                    'raw_pnl': raw_pnl,
                    'fee': fee,
                    'exit_type': hit
                })
                position = None

        # Open new position if signal and no current position
        if sig in ('buy', 'sell') and position is None:
            side = 'long' if sig == 'buy' else 'short'
            # compute notional based on current equity
            notional = equity * position_size_pct * leverage
            size = notional / price if price > 0 else 0
            # ATR at entry (use current i if available)
            atr_val = atr_series[i] if i < len(atr_series) else None
            stop = None
            take = None
            if atr_val is not None:
                if side == 'long':
                    stop = price - atr_val * atr_stop_mult
                    take = price + atr_val * atr_take_mult
                else:
                    stop = price + atr_val * atr_stop_mult
                    take = price - atr_val * atr_take_mult
            fee_open = abs(price * size) * fee_rate
            equity = equity - fee_open
            position = {'side': side, 'entry_ts': bar['ts'], 'entry_price': price, 'size': size, 'stop': stop, 'take': take}
            trades.append({'entry_ts': bar['ts'], 'symbol': None, 'side': side, 'entry_price': price, 'size': size, 'fee_open': fee_open, 'stop': stop, 'take': take})

    # close remaining position at last bar close
    if position is not None:
        last = ohlcv[-1]
        exit_price = last['close']
        side = position['side']
        entry_price = position['entry_price']
        size = position['size']
        if side == 'long':
            raw_pnl = (exit_price - entry_price) * size
        else:
            raw_pnl = (entry_price - exit_price) * size
        fee = abs(exit_price * size) * fee_rate
        pnl_after = raw_pnl - fee
        equity = equity + pnl_after
        trades.append({
            'entry_ts': position['entry_ts'],
            'exit_ts': last['ts'],
            'entry_price': entry_price,
            'exit_price': exit_price,
            'side': side,
            'pnl': pnl_after,
            'raw_pnl': raw_pnl,
            'fee': fee,
            'exit_type': 'close_last'
        })

    total_pnl = equity - balance
    return {
        'initial_balance': balance,
        'final_balance': equity,
        'total_pnl': total_pnl,
        'trades': trades,
        'trades_count': len([t for t in trades if t.get('entry_ts')])
    }