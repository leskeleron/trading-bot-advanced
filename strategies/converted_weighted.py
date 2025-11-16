"""
Converted PineScript strategy -> Python
Implements the same logic as the provided PineScript "Weighted Strategy v1".
Exposes `generate_signals(ohlcv, length=7, atr_len=7)` which returns either
 - a list of signals (same length as ohlcv) where each element is 'buy','sell' or ''
 or
 - a dict {'signals': signals_list, 'atr': atr_series}

ohlcv expected format: list of dicts with keys: 'ts','open','high','low','close','volume'
No external dependencies required.
"""

def _ema(series, period):
    """Return list of EMA values aligned with series using simple recursive formula.
    For the first value, returns the first price as seed.
    series: list of floats
    """
    out = []
    if not series:
        return out
    alpha = 2.0 / (period + 1)
    prev = series[0]
    out.append(prev)
    for v in series[1:]:
        prev = (v - prev) * alpha + prev
        out.append(prev)
    return out


def _atr(ohlcv, period):
    """Compute ATR (Wilder) series aligned with ohlcv closes.
    Returns list of ATR values (float) same length as ohlcv. For first bar ATR equals TR.
    """
    if not ohlcv:
        return []
    trs = []
    for i, bar in enumerate(ohlcv):
        high = bar.get('high')
        low = bar.get('low')
        if i == 0:
            prev_close = bar.get('close')
        else:
            prev_close = ohlcv[i-1].get('close')
        tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        trs.append(tr)

    # Wilder smoothing: first ATR = average of first `period` TRs if available, else first TR
    atr = []
    if len(trs) == 0:
        return atr
    if len(trs) < period:
        # simple average so far
        running = sum(trs) / len(trs)
        atr = [running for _ in trs]
        return atr

    # first ATR value = average of first `period` TRs
    first_atr = sum(trs[:period]) / period
    atr = [first_atr]
    # then Wilder: ATR_t = (ATR_{t-1} * (period-1) + TR_t) / period
    for tr in trs[period:]:
        prev = atr[-1]
        cur = (prev * (period - 1) + tr) / period
        atr.append(cur)
    # prepend initial values to align length
    prefix = [atr[0]] * (period)
    full = prefix + atr[1:] if len(atr) > 1 else prefix
    # if still mismatch, pad/truncate
    if len(full) > len(trs):
        full = full[:len(trs)]
    elif len(full) < len(trs):
        full = full + [full[-1]] * (len(trs) - len(full))
    return full


def generate_signals(ohlcv, length=7, atr_len=7):
    """Generate signals from OHLCV list.
    - length: lookback for volume-weighted average
    - atr_len: ATR length used for stops/takes

    Returns dict {'signals': signals_list, 'atr': atr_series}
    """
    n = len(ohlcv)
    signals = [''] * n

    closes = [b.get('close') for b in ohlcv]
    vols = [b.get('volume') for b in ohlcv]

    # compute weighted average series (volume-weighted average of close over `length` bars)
    wavg = [None] * n
    for i in range(n):
        start = max(0, i - (length - 1))
        sum_pv = 0.0
        sum_v = 0.0
        for j in range(start, i + 1):
            c = closes[j]
            v = vols[j]
            sum_pv += c * v
            sum_v += v
        wavg[i] = (sum_pv / sum_v) if sum_v != 0 else closes[i]

    # compute EMA9
    ema9_series = _ema(closes, 9)

    # compute ATR series
    atr_series = _atr(ohlcv, atr_len)

    # detect crossovers: need previous values
    for i in range(1, n):
        prev_close = closes[i-1]
        cur_close = closes[i]
        prev_w = wavg[i-1]
        cur_w = wavg[i]
        # crossover close crosses above wavg and close > ema9
        ema9 = ema9_series[i]
        longCond = (prev_close <= prev_w and cur_close > cur_w) and (cur_close > ema9)
        shortCond = (prev_close >= prev_w and cur_close < cur_w) and (cur_close < ema9)
        if longCond:
            signals[i] = 'buy'
        elif shortCond:
            signals[i] = 'sell'

    return {'signals': signals, 'atr': atr_series}


if __name__ == '__main__':
    # quick smoke test when executed directly
    sample = []
    # build minimal sample of 30 bars with synthetic data
    for i in range(30):
        sample.append({'ts': i, 'open': 100 + i * 0.1, 'high': 100 + i * 0.12, 'low': 100 + i * 0.08, 'close': 100 + i * 0.1, 'volume': 100 + i})
    res = generate_signals(sample)
    print('signals count:', sum(1 for s in res['signals'] if s))
