"""
Example user strategy translated to Python: simple moving-average crossover.
Implement `generate_signals(ohlcv, fast=9, slow=21)` that returns list of 'buy'/'sell'/'' signals aligned with ohlcv.
"""

def sma(values, window):
    out = []
    for i in range(len(values)):
        start = max(0, i - window + 1)
        s = 0.0
        count = 0
        for j in range(start, i + 1):
            s += values[j]
            count += 1
        out.append(s / count if count > 0 else 0.0)
    return out


def generate_signals(ohlcv, fast=9, slow=21):
    closes = [bar['close'] for bar in ohlcv]
    fast_sma = sma(closes, fast)
    slow_sma = sma(closes, slow)
    signals = [''] * len(ohlcv)
    prev_diff = None
    for i in range(len(ohlcv)):
        diff = fast_sma[i] - slow_sma[i]
        if prev_diff is not None:
            # cross up
            if prev_diff <= 0 and diff > 0:
                signals[i] = 'buy'
            # cross down
            elif prev_diff >= 0 and diff < 0:
                signals[i] = 'sell'
        prev_diff = diff
    return signals
