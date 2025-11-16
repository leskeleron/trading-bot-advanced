Scan Engine README

Overview

This project includes a background scan engine (`scan_engine.py`) that runs a Python strategy across many futures USDT pairs and multiple timeframes. Results are written incrementally to `data/sim_scan_results.jsonl` and can be queried via Flask endpoints.

Quick endpoints

- Start scan (background): POST `/api/sim_bulk_run` with JSON body including `start_scan: true` and options: `timeframes`, `max_symbols`, `throttle_sec`, `strategy`, `use_atr_exits`, `position_size_pct`, `atr_stop_mult`, `atr_take_mult`.
- Scan state: GET `/api/scan_status`
- Scan results (last N): GET `/api/scan_results?last=200`
- Scan summary: GET `/api/scan_summary?last=500`
- Stop scan: POST `/api/stop_scan`

Design notes and safety

- The engine uses a background thread + `ThreadPoolExecutor` to concurrently fetch klines and run backtests. Concurrency defaults to 4 workers but can be tuned using `max_workers` parameter when calling `start_scan`.
- Klines are cached in `data/klines_cache` with a TTL (default 3600s) to reduce repeated `/klines` API calls when re-scanning similar symbol/TF combinations.
- Fetches use basic retries with exponential backoff. Still, scanning the whole market across many timeframes can hit Binance rate limits. Use `throttle_sec` (>=0.4 recommended) and `max_symbols` for controlled tests.
- Results are appended to `data/sim_scan_results.jsonl`. Each line is a JSON object: `{symbol, timeframe, result, ts}` where `result` is the backtest output (may include `total_pnl`, `final_balance`, `trades`, ...).

Recommended test workflow

1. Start the Flask app (if not running):

```powershell
python .\app.py
```

2. Quick controlled test (e.g. top 50 symbols, TFs 1h and 4h):

```powershell
$body = @{
  symbols = ""       # empty => fetch all USDT pairs from Binance
  start_scan = $true
  timeframes = @("1h", "4h")
  max_symbols = 50
  throttle_sec = 0.5
  strategy = "strategy_weighted"
  use_atr_exits = $true
  position_size_pct = 0.01
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/sim_bulk_run" -Method Post -Body $body -ContentType "application/json"
```

3. Monitor status:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/scan_status"
```

4. Tail results (last 200):

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/scan_results?last=200"
```

5. Get summary table (top sorted by PnL):

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/scan_summary?last=200"
```

Operational recommendations

- Start small (max_symbols=20, 1-2 TFs) and increase once you confirm stability.
- Use `throttle_sec >= 0.5` to avoid quick bursts.
- Consider running scans off-peak and/or using cached historical data for very large sweeps.
- Add API key rate-limit monitoring and circuit breakers if you scale to the full market.

Where to go next

- Implement more sophisticated rate-limit aware scheduler (token bucket), prioritize symbols by liquidity, and add optional persistence for partial results into a small DB (SQLite) for faster queries.
- Add a small UI panel (already present) to visualize top results and allow starting/stopping scans.

