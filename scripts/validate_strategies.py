#!/usr/bin/env python3
"""Validate all strategy modules in `strategies/`.

This script imports each Python file in `strategies/`, checks for `generate_signals`,
calls it with a synthetic OHLCV sample, and verifies the return shape/type.
Exits with code 0 on success, 1 on any failures.
"""
import os
import sys
import importlib
import traceback

ROOT = os.path.dirname(os.path.dirname(__file__))
STRAT_DIR = os.path.join(ROOT, 'strategies')

sys.path.insert(0, ROOT)


def make_sample(n=30):
    sample = []
    for i in range(n):
        base = 100.0 + i * 0.1
        sample.append({
            'ts': i,
            'open': base,
            'high': base + 0.12,
            'low': base - 0.12,
            'close': base + 0.05,
            'volume': 100 + i,
        })
    return sample


def validate_module(mod_name, path):
    try:
        spec_name = f"strategies.{mod_name}"
        mod = importlib.import_module(spec_name)
        importlib.reload(mod)
    except Exception:
        return False, f"import failed: {traceback.format_exc()}"

    if not hasattr(mod, 'generate_signals'):
        return False, 'missing generate_signals'

    try:
        sample = make_sample()
        res = mod.generate_signals(sample)
    except Exception:
        return False, f"generate_signals raised: {traceback.format_exc()}"

    # Accept either list or dict with 'signals'
    if isinstance(res, dict):
        signals = res.get('signals')
        if signals is None:
            return False, "dict return missing 'signals' key"
    else:
        signals = res

    if not isinstance(signals, list):
        return False, f"signals not a list (got {type(signals)})"

    if len(signals) != len(sample):
        return False, f"signals length {len(signals)} != sample length {len(sample)}"

    # Check allowed values
    allowed = {'buy', 'sell', ''}
    for s in signals:
        if s not in allowed:
            return False, f"invalid signal value: {s!r}"

    return True, 'ok'


def main():
    if not os.path.isdir(STRAT_DIR):
        print('strategies directory not found', file=sys.stderr)
        sys.exit(1)

    files = [f for f in os.listdir(STRAT_DIR) if f.endswith('.py') and not f.startswith('__')]
    failures = []
    print(f'Found {len(files)} strategy file(s)')
    for f in sorted(files):
        name = f[:-3]
        path = os.path.join(STRAT_DIR, f)
        ok, msg = validate_module(name, path)
        if ok:
            print(f'  OK: {name}')
        else:
            print(f'  FAIL: {name} -> {msg}')
            failures.append((name, msg))

    if failures:
        print('\nValidation failed for %d module(s)' % len(failures))
        for n, m in failures:
            print(f'- {n}: {m}')
        sys.exit(1)
    print('\nAll strategies validated successfully')
    sys.exit(0)


if __name__ == '__main__':
    main()
