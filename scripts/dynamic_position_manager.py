#!/usr/bin/env python3
"""
Dynamic position manager for simulator.
Monitors capital and opens new positions from ranked candidates.
Adds verbose logging and persistence for opened attempts.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import sim_engine
import time
from datetime import datetime
import json
import data_logger

GROWTH_BRACKETS = {
    1.0: 2,
    2.0: 4,
    5.0: 8,
    10.0: 16,
}

TOP_SYMBOLS = [
    'ETHUSDT', 'BTCUSDT', 'BNBUSDT', 'SOLUSDT', 'ADAUSDT',
    'XRPUSDT', 'DOGEUSDT', 'LINKUSDT', 'MATICUSDT', 'AVAXUSDT',
    'UNIUSDT', 'ATOMUSDT', 'LTCUSDT', 'FTMUSDT', 'SUSHIUSDT'
]

LEVERAGE = 50
TIMEFRAMES = ['1m', '5m', '15m', '1h', '4h']
MARGIN_RATIO = 0.8
FORCE_ALL = False  # when True, attempt to open up to ABSOLUTE_MAX_POS regardless of growth brackets
ABSOLUTE_MAX_POS = 20


def get_max_positions_for_equity(equity):
    brackets = sorted(GROWTH_BRACKETS.keys(), reverse=True)
    for bracket in brackets:
        if equity >= bracket:
            return GROWTH_BRACKETS[bracket]
    return GROWTH_BRACKETS[min(GROWTH_BRACKETS.keys())]


def persist_opened_record(opened_file, opened_record):
    try:
        # write atomically to avoid truncation/race conditions
        tmp = opened_file + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(sorted(list(opened_record)), f, ensure_ascii=False, indent=2)
        try:
            os.replace(tmp, opened_file)
        except Exception:
            # fallback to rename on platforms without os.replace semantics
            os.remove(opened_file) if os.path.exists(opened_file) else None
            os.rename(tmp, opened_file)
    except Exception as e:
        print('⚠️ persist_opened_record error:', e)


def append_notification(notifications_file, msg):
    try:
        with open(notifications_file, 'a', encoding='utf-8') as nf:
            nf.write(msg + '\n')
    except Exception:
        pass


def main():
    print('\n' + '=' * 70)
    print('  📈 DYNAMIC POSITION MANAGER - Monitor & Auto-Grow Positions')
    print('=' * 70)

    check_interval = 10
    snapshot_interval = 60
    last_snapshot = time.time()
    notification_interval = 5 * 60
    last_notification = time.time()

    base_dir = os.path.dirname(os.path.dirname(__file__))
    notifications_file = os.path.join(base_dir, 'data', 'notifications.log')
    opened_file = os.path.join(base_dir, 'data', 'opened_from_scan.json')

    # load opened record if exists
    try:
        if os.path.exists(opened_file):
            with open(opened_file, 'r', encoding='utf-8') as f:
                opened_record = set(json.load(f) or [])
        else:
            opened_record = set()
    except Exception:
        opened_record = set()

    try:
        while True:
            try:
                state = sim_engine.load_state()
                equity = float(state.get('equity', state.get('initial_equity', 0.0) or 0.0))
                current_pos = len(state.get('positions', {}))

                max_pos = get_max_positions_for_equity(equity)
                target_pos = ABSOLUTE_MAX_POS if FORCE_ALL else max_pos

                if current_pos < target_pos:
                    print(f"\n🚀 Intentando abrir nuevas posiciones hasta {target_pos} (actual {current_pos})... [force_all={FORCE_ALL}]")

                    pnl_summary = sim_engine.get_pnl_summary_by_symbol_timeframe(use_price_lookup=False)
                    candidates = []
                    if pnl_summary:
                        for k, v in pnl_summary.items():
                            total = float(v.get('realized', 0.0)) + float(v.get('unrealized', 0.0))
                            candidates.append((k, total))

                    existing_keys = set(k for k, _ in candidates)
                    for symbol in TOP_SYMBOLS:
                        for tf in TIMEFRAMES:
                            key = f"{symbol}__{tf}"
                            if key not in existing_keys:
                                candidates.append((key, 0.0))

                    candidates.sort(key=lambda x: x[1], reverse=True)

                    open_symbols = set(state.get('positions', {}).keys())
                    opened_new = 0

                    for key, score in candidates:
                        if current_pos + opened_new >= target_pos:
                            break
                        if key in open_symbols:
                            continue
                        if '__' in key:
                            symbol, tf = key.split('__', 1)
                        else:
                            symbol, tf = key, None

                        payload = {'symbol': symbol, 'action': 'buy', 'leverage': LEVERAGE, 'position_size_pct': MARGIN_RATIO}
                        if tf:
                            payload['timeframe'] = tf

                        try:
                            res = sim_engine.apply_alert(payload)
                            ts = datetime.utcnow().isoformat() + 'Z'
                            if res and not isinstance(res, dict) or (isinstance(res, dict) and 'error' not in res):
                                opened_new += 1
                                open_key = f"{symbol}__{tf if tf else 'default'}"
                                opened_record.add(open_key)
                                persist_opened_record(opened_file, opened_record)
                                msg = f"{ts} - OPENED {symbol} ({tf if tf else 'default'}) — score={score:.4f} res={res}"
                                print('  ✅', msg)
                                append_notification(notifications_file, msg)
                            else:
                                msg = f"{ts} - REJECTED {symbol} ({tf}): {res}"
                                print('  ⚠️', msg)
                                append_notification(notifications_file, msg)
                        except Exception as e:
                            ts = datetime.utcnow().isoformat() + 'Z'
                            msg = f"{ts} - FAILED {symbol} ({tf}): {e}"
                            print('  ⚠️', msg)
                            append_notification(notifications_file, msg)

                    print(f"\n✅ Opened {opened_new} new positions (attempted).")

                # periodic snapshot
                now = time.time()
                if now - last_snapshot >= snapshot_interval:
                    try:
                        st = sim_engine.load_state()
                        trades = st.get('trades', [])
                        positions = st.get('positions', {})
                        pnl_summary = sim_engine.get_pnl_summary_by_symbol_timeframe(use_price_lookup=False)
                        pnl_per_pair = {k: float(v.get('realized', 0.0)) + float(v.get('unrealized', 0.0)) for k, v in pnl_summary.items()}
                        total_pnl = float(st.get('equity', 0.0)) - float(st.get('initial_equity', st.get('equity', 0.0)))
                        data_logger.save_snapshot(trades, positions, pnl_per_pair, total_pnl)
                        persist_opened_record(opened_file, opened_record)
                        last_snapshot = now
                        print(f"🗂️ Snapshot saved. Equity ${st.get('equity', 0.0):.4f}, positions {len(positions)}")
                    except Exception as e:
                        print('⚠️ Snapshot error:', e)

                # periodic notification summary
                if time.time() - last_notification >= notification_interval:
                    try:
                        st = sim_engine.load_state()
                        eq = float(st.get('equity', 0.0))
                        pc = len(st.get('positions', {}))
                        notif = f"{datetime.utcnow().isoformat()}Z - SUMMARY Equity=${eq:.4f} Positions={pc}"
                        append_notification(notifications_file, notif)
                        last_notification = time.time()
                        print('🔔', notif)
                    except Exception as e:
                        print('⚠️ Notification error:', e)

                time.sleep(check_interval)

            except KeyboardInterrupt:
                print('\n\n⛔ Manager stopped')
                return
            except Exception as e:
                print('⚠️ Error in main loop:', e)
                time.sleep(check_interval)

    except Exception as e:
        print('\n❌ Fatal:', e)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('\n❌ Fatal:', e)
        sys.exit(1)
