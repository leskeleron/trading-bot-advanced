<!-- Copilot / AI agent instructions for this repo -->

Purpose

Quick start (environment)

Big-picture architecture
  - `main.py`: real-time console dashboard + periodic snapshots written to `data/pnl_snapshots.jsonl` (JSONL, one object per line).
  - `app.py`: Flask server exposing API endpoints and UI templates under `templates/`.
  - `scan_engine.py`: background thread-pool based scanner/backtester that writes `data/sim_scan_results.jsonl` and uses `data/klines_cache/`.
  - `strategy_runner.py`: fetches OHLCV and contains backtesting helpers. Strategies must conform to the expected interface described below.
  - `sim_engine.py` and `live_executor.py`: simulator and live-exec orchestrators (used by UI and endpoints).

Key conventions & patterns (must-follow)
  - a list of signals aligned to `ohlcv` (strings: `'buy'`, `'sell'`, or `''`), or
  - a dict `{'signals': signals_list, 'atr': atr_series}` (see `strategies/converted_weighted.py`).

Integration points & important endpoints
  - `/api/tradingview_alert` (stores the alert and applies it to the simulator via `sim_engine.apply_alert`).
  - `/api/tradingview_webhook` (intended to process and execute real trades via `binance_real_trading`).

Developer workflows & useful commands

Project-specific parameters & signals

Testing strategies locally

What an AI agent should do first (task checklist)

Files to reference when coding

Additional guidance

```python
def generate_signals(ohlcv):
  # ohlcv: list of dicts {ts, open, high, low, close, volume}
  # return: either a list aligned with ohlcv containing 'buy'|'sell'|''
  # or a dict: {'signals': signals_list, 'atr': atr_series}
  closes = [b['close'] for b in ohlcv]
  n = len(closes)
  signals = [''] * n
  # example: simple moving average crossover stub
  if n > 2:
    for i in range(2, n):
      if closes[i] > closes[i-1] and closes[i-1] <= closes[i-2]:
        signals[i] = 'buy'
      elif closes[i] < closes[i-1] and closes[i-1] >= closes[i-2]:
        signals[i] = 'sell'
  return signals
```

  - Always prefer `BINANCE_MODE=testnet` during development. Confirm `.env` or environment variable is set.
  - Add unit/integration tests that mock `requests` or `binance_client.get_client()` before changing order placement logic.
  - Avoid changing `TRADE_SIZE`, `LEVERAGE`, or min-notional logic without adding explicit tests covering quantization and step sizes (see `_quantize_price` and step-size logic in `process_tradingview_signal`).
  - Changes that affect signature generation or request format must be validated against Binance testnet endpoints and logged in `data/binance_real_trades.jsonl`.
  - If adding new env flags, document them in `.env.example` and in this file.

Validator (smoke-test) helper

```powershell
python .\scripts\validate_strategies.py
```

Unit tests
- A small unit-test suite using Python's builtin `unittest` is included under `tests/`. It mocks network calls to validate `binance_real_trading.py` functions without hitting Binance.
- Run all tests locally:

```powershell
python -m unittest discover -v
```

CI
- The workflow `./.github/workflows/ci-validate.yml` runs both the strategy validator and the unit tests on pushes/PRs.

If anything here is ambiguous or missing, ask the maintainer which workflows they expect to automate (e.g., CI, unit tests, scheduled scans, or a safe test harness for strategies).
A ready-to-copy `.env.example` is included in the repo root — copy to `.env` and fill with your keys. Prefer `BINANCE_MODE=testnet` for development.
A lightweight GitHub Actions workflow `./.github/workflows/ci-validate.yml` runs the strategy validator on PRs/commits.
