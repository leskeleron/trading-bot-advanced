"""Manager for launching isolated live (paper) runs as subprocesses.

Each live run is executed in a separate Python process using
`scripts/live_run_worker.py --run_id <run_id> --params '<json>'`.

This module provides start/stop/list helpers used by `app.py`.
"""
import os
import json
import subprocess
from datetime import datetime
import uuid
import trading_config

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data')
LIVE_RUNS_DIR = os.path.join(DATA_DIR, 'live_runs')


def _ensure_dirs():
    os.makedirs(LIVE_RUNS_DIR, exist_ok=True)


def _make_run_id():
    return datetime.utcnow().strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:6]


def start_live_run(params):
    """Start a live run subprocess.

    params: dict with keys like symbols, timeframes, strategy, initial_equity, leverage, position_size_pct, top_n
    Returns run_id and subprocess PID.
    """
    _ensure_dirs()
    run_id = params.get('run_id') or _make_run_id()
    run_dir = os.path.join(LIVE_RUNS_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)
    # enforce max leverage
    requested_lev = int(params.get('leverage', getattr(trading_config, 'LEVERAGE', 1) or 1))
    max_lev = int(getattr(trading_config, 'LEVERAGE', 50) or 50)
    if requested_lev > max_lev:
        params['leverage'] = max_lev
    else:
        params['leverage'] = requested_lev

    # Auto-topup: support coverage for N concurrent trades
    try:
        auto_topup = bool(params.get('auto_topup', False))
    except Exception:
        auto_topup = False
    if auto_topup:
        # Determine per-trade minimum (min_margin) fallback to TRADE_SIZE
        try:
            min_margin = float(params.get('min_margin', trading_config.TRADE_SIZE))
        except Exception:
            min_margin = float(getattr(trading_config, 'TRADE_SIZE', 0.0) or 0.0)

        # Determine N = number of concurrent trades to cover
        try:
            n = int(params.get('concurrent_trades') or params.get('cover_trades') or params.get('max_concurrent') or 0)
            if not n or n <= 0:
                n = None
        except Exception:
            n = None

        if n is None:
            # try sensible fallbacks: top_n, MAX_TRADES
            try:
                n = int(params.get('top_n')) if params.get('top_n') else None
            except Exception:
                n = None
        if n is None:
            try:
                n = int(getattr(trading_config, 'MAX_TRADES')) if getattr(trading_config, 'MAX_TRADES', None) is not None else None
            except Exception:
                n = None
        # final fallback to 1
        if not n or n <= 0:
            n = 1

        required = float(min_margin) * float(n)

        cur_equity = None
        try:
            cur_equity = float(params.get('initial_equity')) if params.get('initial_equity') is not None else None
        except Exception:
            cur_equity = None

        if not cur_equity or cur_equity < required:
            params['initial_equity'] = float(required)
            params['_auto_topup_applied'] = {'required_equity': required, 'concurrent_trades': n}

    # Write metadata
    meta_path = os.path.join(run_dir, 'meta.json')
    meta = {
        'run_id': run_id,
        'started_at': datetime.utcnow().isoformat() + 'Z',
        'params': params
    }
    try:
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

    # spawn worker process
    worker = os.path.join(os.path.dirname(__file__), 'scripts', 'live_run_worker.py')
    # pass params as JSON string arg
    p = subprocess.Popen([ 'python', worker, '--run_id', run_id, '--params', json.dumps(params) ], cwd=BASE_DIR)

    # save pid
    try:
        with open(os.path.join(run_dir, 'pid'), 'w', encoding='utf-8') as f:
            f.write(str(p.pid))
    except Exception:
        pass

    return {'run_id': run_id, 'pid': p.pid}


def stop_live_run(run_id):
    _ensure_dirs()
    run_dir = os.path.join(LIVE_RUNS_DIR, run_id)
    pid_file = os.path.join(run_dir, 'pid')
    if not os.path.exists(pid_file):
        return {'error': 'no_pid'}
    try:
        with open(pid_file, 'r', encoding='utf-8') as f:
            pid = int(f.read().strip())
    except Exception:
        return {'error': 'bad_pid_file'}
    try:
        os.kill(pid, 15)
    except Exception as e:
        try:
            os.kill(pid, 9)
        except Exception:
            pass
    # mark stopped
    try:
        with open(os.path.join(run_dir, 'stopped_at'), 'w', encoding='utf-8') as f:
            f.write(datetime.utcnow().isoformat() + 'Z')
    except Exception:
        pass
    return {'status': 'stopping', 'pid': pid}


def list_live_runs():
    _ensure_dirs()
    runs = []
    for name in os.listdir(LIVE_RUNS_DIR):
        dirp = os.path.join(LIVE_RUNS_DIR, name)
        meta = {}
        try:
            with open(os.path.join(dirp, 'meta.json'), 'r', encoding='utf-8') as f:
                meta = json.load(f)
        except Exception:
            continue
        runs.append(meta)
    return runs


def get_run_dir(run_id):
    return os.path.join(LIVE_RUNS_DIR, run_id)


def read_run_log(run_id, tail_lines=200):
    run_dir = get_run_dir(run_id)
    log_paths = [os.path.join(run_dir, 'live_exec.log'), os.path.join(run_dir, 'live_exec_state.log')]
    for p in log_paths:
        if os.path.exists(p):
            try:
                with open(p, 'r', encoding='utf-8', errors='replace') as f:
                    lines = f.readlines()
                    if tail_lines and len(lines) > tail_lines:
                        return ''.join(lines[-tail_lines:])
                    return ''.join(lines)
            except Exception:
                return None
    return None


def read_run_state_file(run_id):
    run_dir = get_run_dir(run_id)
    stf = os.path.join(run_dir, 'state.json')
    if os.path.exists(stf):
        try:
            with open(stf, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None
    return None


def get_run_status(run_id):
    run_dir = os.path.join(LIVE_RUNS_DIR, run_id)
    status = {'run_id': run_id}
    metaf = os.path.join(run_dir, 'meta.json')
    if os.path.exists(metaf):
        try:
            with open(metaf, 'r', encoding='utf-8') as f:
                status['meta'] = json.load(f)
        except Exception:
            status['meta'] = {}
    pidf = os.path.join(run_dir, 'pid')
    if os.path.exists(pidf):
        try:
            with open(pidf, 'r', encoding='utf-8') as f:
                status['pid'] = int(f.read().strip())
        except Exception:
            status['pid'] = None
    # include state file if exists
    stf = os.path.join(run_dir, 'state.json')
    if os.path.exists(stf):
        try:
            with open(stf, 'r', encoding='utf-8') as f:
                status['state'] = json.load(f)
        except Exception:
            status['state'] = None
    return status
