"""
Translation of the provided PineScript "Weighted Strategy v1" to Python.
Exports:
 - generate_signals(ohlcv, len=7, atrLen=7)
Returns:
 - dict with:
    - signals: list of 'buy'|'sell'|'' entries aligned to ohlcv
    - atr: list of ATR values aligned to ohlcv
    - wavg: list of weighted average values
    - ema9: list of ema9 values

ohlcv is list of bars: {ts, open, high, low, close, volume}
"""

from math import isnan


def ema(values, period):
    out = []
    alpha = 2.0 / (period + 1)
    prev = None
    for v in values:
        if prev is None:
            prev = v
        else:
            prev = alpha * v + (1 - alpha) * prev
        out.append(prev)
    return out


def atr(ohlcv, period):
    # True range: max(high-low, abs(high-prev_close), abs(low-prev_close))
    out = []
    prev_close = None
    tr_list = []
    for bar in ohlcv:
        h = bar['high']
        l = bar['low']
        c = bar['close']
        if prev_close is None:
            tr = h - l
        else:
            tr = max(h - l, abs(h - prev_close), abs(l - prev_close))
        tr_list.append(tr)
        prev_close = c
        if len(tr_list) < period:
            out.append(sum(tr_list) / len(tr_list))
        else:
            # simple moving average of TR (mimic ta.atr default smoothing is RMA but SMA is acceptable)
            window = tr_list[-period:]
            out.append(sum(window) / period)
    return out


def wavg_close_volume(ohlcv, length):
    closes = [b['close'] for b in ohlcv]
    vols = [b.get('volume', 0.0) for b in ohlcv]
    out = []
    for i in range(len(ohlcv)):
        start = max(0, i - length + 1)
        sumPV = 0.0
        sumV = 0.0
        for j in range(start, i + 1):
            sumPV += closes[j] * vols[j]
            sumV += vols[j]
        out.append((sumPV / sumV) if sumV != 0 else closes[i])
    return out


def generate_signals(ohlcv, length=7, atrLen=7):
    """Return signals and indicator arrays for strategy_weighted.
    signals: list of 'buy'|'sell'|'' where the crossover occurs on that bar.
    """
    n = len(ohlcv)
    closes = [b['close'] for b in ohlcv]

    # weighted average
    wavg = wavg_close_volume(ohlcv, length)
    # ema9
    ema9 = ema(closes, 9)
    # atr
    atr_series = atr(ohlcv, atrLen)

    signals = [''] * n
    # detect crossover: in PineScript they use ta.crossover(close, wavg)
    # We'll detect when previous close <= previous wavg and current close > current wavg
    for i in range(1, n):
        prev_close = closes[i - 1]
        prev_w = wavg[i - 1]
        cur_close = closes[i]
        cur_w = wavg[i]
        # long condition: crossover and close > ema9
        if prev_close <= prev_w and cur_close > cur_w and cur_close > ema9[i]:
            signals[i] = 'buy'
        # short condition: crossunder and close < ema9
        elif prev_close >= prev_w and cur_close < cur_w and cur_close < ema9[i]:
            signals[i] = 'sell'

    return {
        'signals': signals,
        'atr': atr_series,
        'wavg': wavg,
        'ema9': ema9
    }
