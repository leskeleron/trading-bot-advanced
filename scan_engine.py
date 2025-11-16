"""
Background scan engine with thread-pool, kline caching, and retry/backoff.
Writes incremental results to `data/sim_scan_results.jsonl` and exposes state via `get_state()`.
"""
import threading
import time
import os
import json
from datetime import datetime
import hashlib
import concurrent.futures
import binance_client
import strategy_runner

LOCK = threading.Lock()
_state = {
    'running': False,
    'started_at': None,
    'stopped_at': None,
    'progress': 0.0,
    'total_tasks': 0,
    'completed': 0,
    'current': None,
}
_worker = None
_aggregator_worker = None
_aggregator_stop = threading.Event()

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data')
RESULTS_FILE = os.path.join(DATA_DIR, 'sim_scan_results.jsonl')
KLINES_CACHE_DIR = os.path.join(DATA_DIR, 'klines_cache')


def _ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(KLINES_CACHE_DIR, exist_ok=True)


def get_state():
    with LOCK:
        return dict(_state)


def stop_scan():
    with LOCK:
        _state['running'] = False


def _write_result(obj):
    _ensure_dirs()
    with open(RESULTS_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')


def _cache_filename(symbol, tf, limit):
    key = f"{symbol}_{tf}_{limit}"
    h = hashlib.sha256(key.encode('utf-8')).hexdigest()
    return os.path.join(KLINES_CACHE_DIR, f"{h}.json")


def fetch_ohlcv_with_cache(client, symbol, interval, limit, cache_ttl=3600, retries=3, base_backoff=0.5):
    _ensure_dirs()
    cache_file = _cache_filename(symbol, interval, limit)
    # return cached if fresh
    try:
        if os.path.exists(cache_file):
            mtime = os.path.getmtime(cache_file)
            age = time.time() - mtime
            if age < cache_ttl:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
    except Exception:
        pass

    last_exc = None
    for attempt in range(retries):
        try:
            data = strategy_runner.fetch_ohlcv(client, symbol, interval=interval, limit=limit)
            # persist to cache (best-effort)
            try:
                with open(cache_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f)
            except Exception:
                pass
            return data
        except Exception as e:
            last_exc = e
            backoff = base_backoff * (2 ** attempt)
            time.sleep(backoff + (0.05 * attempt))
    # final raise
    raise last_exc


def start_scan(symbols, timeframes, strategy_module_name='strategy_weighted', interval='1h', limit=500,
               use_atr_exits=True, position_size_pct=0.01, atr_stop_mult=1.5, atr_take_mult=3.0,
               leverage=1.0, throttle_sec=0.5, max_symbols=None, max_workers=4, cache_ttl=3600):
    """Start a background thread which schedules tasks in a ThreadPoolExecutor.
    This function returns immediately after scheduling the background worker.
    """
    global _worker

    with LOCK:
        if _state.get('running'):
            return {'status': 'error', 'error': 'scan already running'}

    def _background():
        with LOCK:
            _state['running'] = True
            _state['started_at'] = datetime.utcnow().isoformat() + 'Z'
            _state['stopped_at'] = None
            _state['progress'] = 0.0
            _state['completed'] = 0
            _state['current'] = None
            _state['total_tasks'] = 0

        # Start background aggregator to keep pair_progress.json fresh
        try:
            import os
            agg_iv = int(os.getenv('START_AGGREGATOR_INTERVAL', '30') or 30)
        except Exception:
            agg_iv = 30
        start_aggregator(interval_sec=agg_iv)

        client = binance_client.get_client()

        # determine symbol list
        if not symbols:
            try:
                info = client.futures_exchange_info()
                syms = [s['symbol'] for s in info['symbols'] if s['symbol'].endswith('USDT')]
            except Exception:
                syms = []
        else:
            syms = list(symbols)

        if max_symbols:
            syms = syms[:max_symbols]

        tasks = [(s, tf) for s in syms for tf in timeframes]

        with LOCK:
            _state['total_tasks'] = len(tasks)

        # clear results file
        _ensure_dirs()
        try:
            open(RESULTS_FILE, 'w', encoding='utf-8').close()
        except Exception:
            pass

        # attempt to import strategy module
        try:
            strategy_mod = __import__(strategy_module_name)
        except Exception:
            strategy_mod = None

        # worker function executed in threadpool
        def worker_task(sym, tf, idx):
            with LOCK:
                if not _state['running']:
                    return
                _state['current'] = {'symbol': sym, 'timeframe': tf, 'idx': idx}
            try:
                ohlcv = None
                try:
                    ohlcv = fetch_ohlcv_with_cache(client, sym, interval=tf, limit=limit, cache_ttl=cache_ttl)
                except Exception as e:
                    _write_result({'symbol': sym, 'timeframe': tf, 'error': f'fetch_ohlcv_error: {e}', 'ts': datetime.utcnow().isoformat() + 'Z'})
                    return

                if not ohlcv:
                    _write_result({'symbol': sym, 'timeframe': tf, 'error': 'no_data', 'ts': datetime.utcnow().isoformat() + 'Z'})
                    return

                # generate signals
                sig_res = None
                try:
                    if strategy_mod and hasattr(strategy_mod, 'generate_signals'):
                        sig_res = strategy_mod.generate_signals(ohlcv)
                except Exception:
                    sig_res = None

                if isinstance(sig_res, dict):
                    signals = sig_res.get('signals')
                    atr_series = sig_res.get('atr')
                else:
                    signals = sig_res
                    atr_series = None

                if use_atr_exits:
                    bt = strategy_runner.run_backtest_with_atr_exits(ohlcv, signals or [], atr_series or [],
                                                                     atr_stop_mult=atr_stop_mult, atr_take_mult=atr_take_mult,
                                                                     initial_balance=1000.0, position_size_pct=position_size_pct,
                                                                     leverage=leverage)
                else:
                    bt = strategy_runner.run_backtest_from_signals(ohlcv, signals or [], initial_balance=1000.0, position_size_pct=position_size_pct)

                res = {'symbol': sym, 'timeframe': tf, 'result': bt, 'ts': datetime.utcnow().isoformat() + 'Z'}
                _write_result(res)
            except Exception as e:
                _write_result({'symbol': sym, 'timeframe': tf, 'error': str(e), 'ts': datetime.utcnow().isoformat() + 'Z'})
            finally:
                with LOCK:
                    _state['completed'] += 1
                    _state['progress'] = _state['completed'] / max(1, _state.get('total_tasks', 1))
                # throttle per-task to be polite to API
                time.sleep(throttle_sec)

        # run threadpool
        max_workers_eff = max(1, min(max_workers, (os.cpu_count() or 2)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers_eff) as ex:
            futures = []
            for idx, (sym, tf) in enumerate(tasks, start=1):
                with LOCK:
                    if not _state['running']:
                        break
                futures.append(ex.submit(worker_task, sym, tf, idx))

            # wait for all to finish, but allow stop_scan to set running False
            for fut in concurrent.futures.as_completed(futures):
                with LOCK:
                    if not _state['running']:
                        break
                # consume exceptions so they are visible in logs
                try:
                    fut.result()
                except Exception:
                    pass

        with LOCK:
            _state['running'] = False
            _state['stopped_at'] = datetime.utcnow().isoformat() + 'Z'
            _state['current'] = None

    _worker = threading.Thread(target=_background, daemon=True)
    _worker.start()
    return {'status': 'ok', 'started_at': datetime.utcnow().isoformat() + 'Z'}


def fetch_results(last_n=1000):
    _ensure_dirs()
    if not os.path.exists(RESULTS_FILE):
        return []
    out = []
    try:
        with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    continue
    except Exception:
        return []
    return out[-last_n:]


def _run_aggregator_periodically(interval_sec=30):
    """Background thread to periodically run the aggregator script."""
    global _aggregator_worker, _aggregator_stop
    try:
        import subprocess
        while not _aggregator_stop.is_set():
            try:
                # Run aggregator script to update pair_progress.json
                subprocess.run(['python', 'scripts/aggregate_pair_progress.py'], 
                              cwd=BASE_DIR, check=False, capture_output=True, timeout=60)
            except Exception as e:
                print(f"Aggregator run error: {e}")
            # Wait for next interval
            _aggregator_stop.wait(interval_sec)
    except Exception as e:
        print(f"Aggregator thread error: {e}")
    finally:
        _aggregator_worker = None


def start_aggregator(interval_sec=30):
    """Start background aggregator thread if not already running."""
    global _aggregator_worker, _aggregator_stop
    if _aggregator_worker is not None and _aggregator_worker.is_alive():
        return  # Already running
    _aggregator_stop.clear()
    _aggregator_worker = threading.Thread(target=_run_aggregator_periodically, args=(interval_sec,), daemon=True)
    _aggregator_worker.start()


def stop_aggregator():
    """Stop the background aggregator thread."""
    global _aggregator_stop
    _aggregator_stop.set()