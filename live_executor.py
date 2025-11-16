"""
Real-time live trading executor for paper trading simulator.
Runs strategy continuously, fetches latest klines, generates signals, executes trades.
"""

import os
import json
import threading
import time
import importlib
from datetime import datetime
import sim_engine
import strategy_runner
import binance_client
import trading_config
from concurrent.futures import ThreadPoolExecutor
import math
import random

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
EXEC_STATE_FILE = os.path.join(DATA_DIR, 'live_exec_state.json')
EXEC_LOG_FILE = os.path.join(DATA_DIR, 'live_exec.log')

# Global executor state
_executor_thread = None
_executor_running = False
_executor_state = {
    'running': False,
    'symbols': [],
    'strategy': None,
    'timeframe': '1h',
    'started_at': None,
    'signals_generated': 0,
    'trades_executed': 0,
    'last_update': None,
    'status_msg': 'Idle'
}
_executor_lock = threading.Lock()
_last_trade_at = {}  # symbol -> epoch seconds of last trade


def log_exec(msg):
    """Log executor activity."""
    ts = datetime.utcnow().isoformat()
    log_entry = f"[{ts}] {msg}\n"
    try:
        with open(EXEC_LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(log_entry)
    except Exception:
        pass
    try:
        print(f"EXECUTOR: {msg}")
    except Exception:
        # ignore console encoding errors
        try:
            # fallback: encode and write bytes
            bs = f"EXECUTOR: {msg}\n".encode('utf-8', errors='replace')
            import sys
            sys.stdout.buffer.write(bs)
        except Exception:
            pass


def get_executor_state():
    """Get current executor state."""
    with _executor_lock:
        return _executor_state.copy()


def save_executor_state():
    """Save executor state to file."""
    try:
        with open(EXEC_STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(_executor_state, f, indent=2, ensure_ascii=False)
    except Exception as e:
        log_exec(f"Error saving state: {e}")
    # persist last trade timestamps as part of state
    try:
        st = {'last_trade_at': _last_trade_at}
        with open(EXEC_STATE_FILE + '.meta', 'w', encoding='utf-8') as f:
            json.dump(st, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def load_executor_state():
    """Load executor state from file."""
    global _executor_state
    if os.path.exists(EXEC_STATE_FILE):
        try:
            with open(EXEC_STATE_FILE, 'r', encoding='utf-8') as f:
                state = json.load(f)
                _executor_state.update(state)
        except Exception as e:
            log_exec(f"Error loading state: {e}")
    return _executor_state


def _load_last_trade_map():
    try:
        meta_file = EXEC_STATE_FILE + '.meta'
        if os.path.exists(meta_file):
            with open(meta_file, 'r', encoding='utf-8') as f:
                d = json.load(f)
                m = d.get('last_trade_at') or {}
                # convert str keys to floats
                for k, v in m.items():
                    try:
                        _last_trade_at[k] = float(v)
                    except Exception:
                        continue
    except Exception:
        pass


def _fetch_ohlcv_with_retries(client, symbol, interval, limit=100, throttle_sec=0.25, max_retries=3):
    """Fetch klines with jittered exponential backoff.

    Returns list of ohlcv dicts or empty list on failure.
    """
    attempt = 0
    base = float(max(throttle_sec, 0.05))
    max_backoff = 8.0
    while attempt <= int(max_retries):
        try:
            klines = strategy_runner.fetch_ohlcv(client, symbol, interval=interval, limit=limit)
            if klines:
                return klines
            # empty response treat as retryable
            raise Exception('empty_klines')
        except Exception as e:
            attempt += 1
            if attempt > int(max_retries):
                log_exec(f"fetch_ohlcv failed for {symbol} {interval} after {attempt} attempts: {e}")
                return []
            # jittered exponential backoff
            backoff = min(base * (2 ** (attempt - 1)), max_backoff)
            jitter = random.uniform(0, base)
            sleep_time = backoff + jitter
            log_exec(f"fetch_ohlcv retry {attempt} for {symbol} {interval}, sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
    return []


def start_live_execution(symbols, strategy_name='strategy_weighted', timeframe='1h',
                         position_size_pct=1.0, leverage=1, fee_rate=0.0004,
                         timeframes=None, throttle_sec=0.25, top_n=None):
    """Start continuous live trading execution."""
    global _executor_thread, _executor_running

    with _executor_lock:
        if _executor_running:
            return {'status': 'error', 'message': 'Executor already running'}

        try:
            strategy_module = importlib.import_module(strategy_name)
            if not hasattr(strategy_module, 'generate_signals'):
                return {'status': 'error', 'message': f'Strategy {strategy_name} missing generate_signals()'}
        except Exception as e:
            return {'status': 'error', 'message': f'Error loading strategy: {e}'}

        try:
            sim_state = sim_engine.load_state()
            if not sim_state:
                initial_equity = trading_config.TOTAL_CAPITAL if hasattr(trading_config, 'TOTAL_CAPITAL') else 10000
                sim_state = sim_engine.reset_state(initial_equity)
        except Exception as e:
            return {'status': 'error', 'message': f'Error initializing simulator: {e}'}

        # load persisted last-trade map if exists
        try:
            _load_last_trade_map()
        except Exception:
            pass

        # If user passed special value to run on all tradable pairs, fetch and replace symbols
        client = binance_client.get_client()
        if not symbols or (isinstance(symbols, (list, tuple)) and len(symbols) == 0) or symbols == 'ALL' or symbols == ['ALL']:
            try:
                symbols = binance_client.get_tradable_symbols(client)
            except Exception as e:
                log_exec(f"Error fetching tradable symbols: {e}")
                symbols = []

        # If top_n requested, fetch 24h tickers and pick top by quoteVolume
        try:
            if top_n is not None and top_n > 0:
                tickers = binance_client.get_24h_tickers(client)
                # build map symbol -> volume (prefer quoteVolume)
                vol_map = {}
                for t in tickers:
                    sym = t.get('symbol')
                    if not sym:
                        continue
                    qv = t.get('quoteVolume') or t.get('quoteQty') or t.get('volume') or t.get('qty') or 0
                    try:
                        vol_map[sym] = float(qv)
                    except Exception:
                        vol_map[sym] = 0.0
                # filter symbols to only those present and sort
                filtered = [s for s in symbols if s in vol_map]
                filtered.sort(key=lambda s: vol_map.get(s, 0.0), reverse=True)
                symbols = filtered[:int(top_n)]
                log_exec(f"Filtered to top {top_n} symbols by 24h volume")
        except Exception as e:
            log_exec(f"Top-N filtering error: {e}")

        # Align simulator position size pct and leverage to trading config / requested params
        try:
            equity_now = float(sim_state.get('equity', sim_state.get('initial_equity', trading_config.TOTAL_CAPITAL)))
            # Compute pos_size_pct so that each trade uses TRADE_SIZE absolute amount pre-leverage
            if hasattr(trading_config, 'TRADE_SIZE') and trading_config.TRADE_SIZE and equity_now > 0:
                sim_state['position_size_pct'] = float(trading_config.TRADE_SIZE) / float(equity_now)
            else:
                sim_state['position_size_pct'] = float(position_size_pct) / 100.0
            # Leverage: prefer provided param, otherwise config
            sim_state['leverage'] = int(leverage if leverage and leverage > 0 else getattr(trading_config, 'LEVERAGE', 1))
            sim_state['fee_rate'] = float(fee_rate)
            sim_engine.save_state(sim_state)
        except Exception as e:
            log_exec(f"Warning: could not align sim state: {e}")

        # Build last-trade map from simulator state to enforce cooldowns across restarts
        try:
            _last_trade_at.clear()
            trades = sim_state.get('trades', []) or []
            for t in trades:
                sym = t.get('symbol')
                ts = t.get('ts') or t.get('timestamp')
                if not sym or not ts:
                    continue
                try:
                    # handle trailing Z
                    if ts.endswith('Z'):
                        ts = ts[:-1]
                    dt = datetime.fromisoformat(ts)
                    epoch = dt.timestamp()
                    prev = _last_trade_at.get(sym)
                    if not prev or epoch > prev:
                        _last_trade_at[sym] = epoch
                except Exception:
                    continue
        except Exception as e:
            log_exec(f"Could not build last-trade map: {e}")

        _executor_state['running'] = True
        _executor_state['symbols'] = symbols
        _executor_state['strategy'] = strategy_name
        # support multiple timeframes
        if timeframes is None:
            # accept single timeframe param for backward compat
            timeframes = [timeframe]
        elif isinstance(timeframes, str):
            timeframes = [t.strip() for t in timeframes.split(',') if t.strip()]

        _executor_state['timeframe'] = ','.join(timeframes)
        _executor_state['started_at'] = datetime.utcnow().isoformat()
        _executor_state['signals_generated'] = 0
        _executor_state['trades_executed'] = 0
        _executor_state['status_msg'] = f'Starting execution on {len(symbols)} symbols'
        _executor_running = True

        _executor_thread = threading.Thread(
            target=_executor_loop,
            args=(symbols, strategy_name, timeframes, position_size_pct, leverage, fee_rate, throttle_sec),
            daemon=True
        )
        _executor_thread.start()

        # start summary thread
        try:
            _summary = threading.Thread(target=_summary_thread, daemon=True)
            _summary.start()
        except Exception as e:
            log_exec(f"Could not start summary thread: {e}")

        save_executor_state()
        log_exec(f"Started execution: {symbols} with {strategy_name} on {timeframe}")

    return {'status': 'ok', 'message': 'Executor started'}


def stop_live_execution():
    """Stop live trading execution."""
    global _executor_running, _executor_thread

    with _executor_lock:
        _executor_running = False
        _executor_state['running'] = False
        _executor_state['status_msg'] = 'Stopped'
        save_executor_state()

    # Wait for thread to finish (max 5 seconds)
    if _executor_thread and _executor_thread.is_alive():
        _executor_thread.join(timeout=5)
        _executor_thread = None

    log_exec("Executor stopped by user")
    return {'status': 'ok', 'message': 'Executor stopped'}


def _executor_loop(symbols, strategy_name, timeframes, position_size_pct, leverage, fee_rate, throttle_sec=0.25):
    """Main executor loop: fetch klines, generate signals, execute trades."""
    global _executor_running
    client = binance_client.get_client()
    strategy_module = importlib.import_module(strategy_name)
    kline_cache = {}
    update_interval = getattr(trading_config, 'UPDATE_INTERVAL', 60)
    last_fetch = {}
    # concurrency limit for parallel fetches
    concurrency = int(getattr(trading_config, 'EXEC_CONCURRENCY', 6))

    try:
        while _executor_running:
            try:
                with _executor_lock:
                    if not _executor_running:
                        break

                # Build tasks for all symbol-timeframe pairs
                tasks = []
                for symbol in symbols:
                    for tf in timeframes:
                        tasks.append((symbol, tf))

                results = {}

                # Use ThreadPoolExecutor to fetch klines in parallel (bounded concurrency)
                with ThreadPoolExecutor(max_workers=min(concurrency, max(1, len(tasks)))) as executor:
                    future_map = {}
                    for symbol, tf in tasks:
                        key = (symbol, tf)
                        now = time.time()
                        # simple cache check: don't refetch if recently fetched
                        if key in last_fetch and (now - last_fetch[key]) < 20 and key in kline_cache:
                            results[key] = kline_cache[key]
                            continue
                        # submit fetch
                        future = executor.submit(_fetch_ohlcv_with_retries, client, symbol, tf, 100, throttle_sec, 4)
                        future_map[future] = key

                    # collect fetched results
                    for fut in future_map:
                        key = future_map[fut]
                        try:
                            ohlcv = fut.result(timeout=20)
                        except Exception as e:
                            ohlcv = []
                            log_exec(f"Fetch future error for {key}: {e}")
                        results[key] = ohlcv
                        if ohlcv:
                            kline_cache[key] = ohlcv
                            last_fetch[key] = time.time()

                # Process results sequentially to avoid simulator races
                for (symbol, tf) in tasks:
                    try:
                        key = (symbol, tf)
                        ohlcv = results.get(key, []) or []
                        if not ohlcv or len(ohlcv) < 10:
                            # insufficient data
                            continue

                        try:
                            signal_result = strategy_module.generate_signals(ohlcv)
                        except TypeError:
                            signal_result = strategy_module.generate_signals(ohlcv, length=7, atrLen=7)

                        signals = signal_result.get('signals') if isinstance(signal_result, dict) else signal_result
                        if not signals:
                            with _executor_lock:
                                _executor_state['signals_generated'] += 1
                            continue

                        latest_signal = signals[-1]
                        current_price = ohlcv[-1][4]

                        sim_state = sim_engine.load_state()
                        current_position = sim_state.get('positions', {}).get(symbol)

                        action = None
                        if latest_signal > 0:
                            if not current_position or current_position.get('side') != 'LONG':
                                action = 'BUY'
                        elif latest_signal < 0:
                            if not current_position or current_position.get('side') != 'SHORT':
                                action = 'SELL'
                        else:
                            if current_position:
                                action = 'CLOSE'

                        if action and current_price > 0:
                            equity = sim_state.get('equity', 10000)
                            pos_pct = float(sim_state.get('position_size_pct', position_size_pct / 100.0))
                            use_leverage = int(sim_state.get('leverage', leverage))
                            position_size_value = float(equity) * pos_pct * use_leverage
                            position_size = position_size_value / current_price

                            max_trades = getattr(trading_config, 'MAX_TRADES', None)
                            trade_size = getattr(trading_config, 'TRADE_SIZE', None)
                            open_positions_count = len(sim_state.get('positions', {}) or {})
                            max_trades = getattr(trading_config, 'MAX_TRADES', None)
                            trade_size = getattr(trading_config, 'TRADE_SIZE', None)
                            open_positions_count = len(sim_state.get('positions', {}) or {})

                            if action in ('BUY', 'SELL'):
                                # enforce per-symbol cooldown
                                cooldown = int(getattr(trading_config, 'PER_SYMBOL_COOLDOWN_SEC', 300))
                                last_ts = _last_trade_at.get(symbol)
                                if last_ts is not None:
                                    if (time.time() - float(last_ts)) < float(cooldown):
                                        log_exec(f"Skipping open {symbol} {tf}: cooldown active ({int(time.time()-last_ts)}s<{cooldown}s)")
                                        action = None

                                if max_trades is not None and open_positions_count >= int(max_trades):
                                    log_exec(f"Skipping open {symbol} {tf}: max trades reached ({open_positions_count}/{max_trades})")
                                    action = None

                                if action and trade_size is not None:
                                    if float(equity) < float(trade_size) * 0.5:
                                        log_exec(f"Skipping open {symbol} {tf}: insufficient equity for trade_size (${trade_size})")
                                        action = None

                            if action and position_size > 0:
                                trade_payload = {
                                    'symbol': symbol,
                                    'action': action,
                                    'price': current_price,
                                    'size': position_size,
                                    'timeframe': tf,
                                    'timestamp': datetime.utcnow().isoformat()
                                }

                                # apply trade serially
                                try:
                                    sim_state = sim_engine.apply_alert(trade_payload)
                                    # update last trade timestamp for cooldowns
                                    try:
                                        _last_trade_at[symbol] = time.time()
                                        # persist meta immediately
                                        try:
                                            with open(EXEC_STATE_FILE + '.meta', 'w', encoding='utf-8') as mf:
                                                json.dump({'last_trade_at': _last_trade_at}, mf, ensure_ascii=False, indent=2)
                                        except Exception:
                                            pass
                                    except Exception:
                                        pass
                                except Exception as se:
                                    log_exec(f"Error applying trade for {symbol}: {se}")
                                    sim_state = sim_engine.load_state()

                                with _executor_lock:
                                    _executor_state['trades_executed'] += 1
                                    _executor_state['last_update'] = datetime.utcnow().isoformat()
                                    _executor_state['status_msg'] = f"Executed {action} on {symbol} {tf} @ {current_price:.2f}"

                                log_exec(f"Trade: {action} {symbol} {tf} {position_size:.4f} @ {current_price:.2f}")

                        with _executor_lock:
                            _executor_state['signals_generated'] += 1

                    except Exception as e:
                        log_exec(f"Error processing {symbol} {tf}: {e}")
                        continue

                with _executor_lock:
                    _executor_state['last_update'] = datetime.utcnow().isoformat()

                save_executor_state()

                time.sleep(update_interval)

            except Exception as e:
                log_exec(f"Executor loop error: {e}")
                time.sleep(5)

    finally:
        with _executor_lock:
            _executor_running = False
            _executor_state['running'] = False
        log_exec("Executor loop ended")


def _summary_thread():
    """Background thread that periodically writes a leaderboard summary to file."""
    data_file = os.path.join(DATA_DIR, 'leaderboard.json')
    interval = getattr(trading_config, 'UPDATE_INTERVAL', 300)  # default 5m
    while _executor_running:
        try:
            st = sim_engine.load_state()
            trades = st.get('trades', []) or []
            stats = {}
            for t in trades:
                sym = t.get('symbol')
                if not sym:
                    continue
                stats.setdefault(sym, {'pnl': 0.0, 'count': 0})
                pnl = float(t.get('pnl') or t.get('raw_pnl') or 0.0)
                stats[sym]['pnl'] += pnl
                stats[sym]['count'] += 1
            rows = [{'symbol': s, 'pnl': v['pnl'], 'count': v['count']} for s, v in stats.items()]
            rows.sort(key=lambda r: r['pnl'], reverse=True)
            # write top 50
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(data_file, 'w', encoding='utf-8') as f:
                json.dump({'timestamp': datetime.utcnow().isoformat(), 'rows': rows[:50]}, f, ensure_ascii=False, indent=2)
            # also emit via SocketIO if available
            try:
                from app import socketio
                socketio.emit('leaderboard_update', {'rows': rows[:50], 'timestamp': datetime.utcnow().isoformat()})
            except Exception:
                pass
        except Exception as e:
            log_exec(f"Summary thread error: {e}")
        # sleep
        for _ in range(int(interval)):
            if not _executor_running:
                break
            time.sleep(1)


def get_live_status():
    """Get current live execution status."""
    state = get_executor_state()
    return {
        'status': 'ok',
        'executor': state
    }
