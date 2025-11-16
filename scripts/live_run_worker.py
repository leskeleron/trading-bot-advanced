"""Worker script that runs a live_executor in an isolated process for a given run_id.

Usage:
  python scripts/live_run_worker.py --run_id <run_id> --params '<json-string-of-params>'

This script sets per-run paths for `sim_engine` and `live_executor` by
assigning module-level variables before starting the executor.
"""
import os
import sys
import argparse
import json
from datetime import datetime


def _parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--run_id', required=True)
    p.add_argument('--params', required=False, default='{}')
    return p.parse_args()


def main():
    args = _parse_args()
    run_id = args.run_id
    try:
        params = json.loads(args.params)
    except Exception:
        params = {}

    base_dir = os.path.dirname(os.path.dirname(__file__))
    data_dir = os.path.join(base_dir, 'data')
    run_dir = os.path.join(data_dir, 'live_runs', run_id)
    os.makedirs(run_dir, exist_ok=True)

    # Set per-run file paths on sim_engine and later on live_executor
    # Import sim_engine early and override its STATE_FILE
    try:
        import sim_engine
        import trading_config
    except Exception as e:
        print(f"Worker: could not import sim_engine: {e}")
        sys.exit(2)

    sim_engine.STATE_FILE = os.path.join(run_dir, 'state.json')

    # Initialize state file if not exists
    try:
        if not os.path.exists(sim_engine.STATE_FILE):
            equity = params.get('initial_equity') or params.get('equity') or None
            sim_engine.reset_state(equity)
        # Align sim state: position_size_pct (based on TRADE_SIZE) and leverage
        try:
            st = sim_engine.load_state()
            equity_now = float(st.get('equity', st.get('initial_equity', params.get('initial_equity') or getattr(trading_config, 'TOTAL_CAPITAL', 0.0))))
            # position_size_pct: explicit param overrides, else compute from TRADE_SIZE
            if params.get('position_size_pct') is not None:
                st['position_size_pct'] = float(params.get('position_size_pct'))
            else:
                try:
                    trade_size = float(getattr(trading_config, 'TRADE_SIZE', 0.0) or 0.0)
                    if trade_size and equity_now > 0:
                        st['position_size_pct'] = float(trade_size) / float(equity_now)
                except Exception:
                    pass
            # leverage: param overrides config
            try:
                requested_lev = int(params.get('leverage', getattr(trading_config, 'LEVERAGE', 1) or 1))
            except Exception:
                requested_lev = int(getattr(trading_config, 'LEVERAGE', 1) or 1)
            max_lev = int(getattr(trading_config, 'LEVERAGE', 50) or 50)
            st['leverage'] = min(requested_lev, max_lev)
            # fee_rate override
            if params.get('fee_rate') is not None:
                try:
                    st['fee_rate'] = float(params.get('fee_rate'))
                except Exception:
                    pass
            sim_engine.save_state(st)
        except Exception as e:
            print(f"Worker: could not align sim state: {e}")
    except Exception as e:
        print(f"Worker: could not init sim state: {e}")

    # Now import live_executor and override its file paths
    try:
        import live_executor
    except Exception as e:
        print(f"Worker: could not import live_executor: {e}")
        sys.exit(3)

    live_executor.EXEC_STATE_FILE = os.path.join(run_dir, 'live_exec_state.json')
    live_executor.EXEC_LOG_FILE = os.path.join(run_dir, 'live_exec.log')

    # persist a simple run heartbeat / ready file
    try:
        with open(os.path.join(run_dir, 'worker_started'), 'w', encoding='utf-8') as f:
            f.write(json.dumps({'start_ts': datetime.utcnow().isoformat() + 'Z', 'params': params}))
    except Exception:
        pass

    # Start the executor with provided params
    try:
        symbols = params.get('symbols', None)
        strategy = params.get('strategy', getattr(__import__('trading_config'), 'STRATEGY', 'strategy_weighted'))
        timeframes = params.get('timeframes', ['1h'])
        leverage = int(params.get('leverage', getattr(__import__('trading_config'), 'LEVERAGE', 1)))
        position_size_pct = float(params.get('position_size_pct', getattr(__import__('trading_config'), 'POSITION_SIZE_PCT', 0.01)))
        top_n = params.get('top_n', None)

        print(f"Worker: starting live_executor for run {run_id} - symbols: {symbols} timeframes: {timeframes}")
        res = live_executor.start_live_execution(
            symbols=symbols,
            strategy_name=strategy,
            timeframes=timeframes,
            leverage=leverage,
            position_size_pct=position_size_pct,
            top_n=top_n
        )
        print(f"Worker: executor start response: {res}")
    except Exception as e:
        print(f"Worker: error starting executor: {e}")
        try:
            import traceback
            traceback.print_exc()
        except Exception:
            pass

    # Keep the process alive while executor runs (live_executor uses threads)
    try:
        while True:
            # if process receives termination, it will exit
            import time
            time.sleep(5)
    except KeyboardInterrupt:
        try:
            live_executor.stop_live_execution()
        except Exception:
            pass


if __name__ == '__main__':
    main()
