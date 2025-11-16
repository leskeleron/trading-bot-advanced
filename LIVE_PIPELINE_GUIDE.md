# 🚀 Live Trading Pipeline - Complete Guide

## Overview

The **Live Pipeline** enables real-time scanning across all trading pairs and timeframes, with automated data aggregation and a live dashboard showing moment-to-moment PnL updates.

**All features tested and working!** ✅

---

## 🎯 Quick Start (30 seconds)

### 1. Start Flask Server
```bash
$env:BINANCE_MODE='testnet'
python app.py
```

### 2. Launch a Scan
```bash
python scripts/launch_full_scan_all_pairs.py --max_symbols 100 --timeframes 1h,4h --limit 500
```

### 3. View Live Dashboard
Open browser: **http://localhost:5000/dashboard_scan**

The dashboard will auto-refresh every 5 seconds showing:
- 📊 Total aggregated PnL
- 🏆 Top 20 most profitable pairs
- 📈 PnL chart over time
- 🎯 Winrate and trade statistics
- ⏱️ Scan progress with ETA

---

## 🏗️ Architecture

### Components

```
┌─────────────────────────────────────────────────────────┐
│  Flask Server (app.py)                                  │
│  ├─ /dashboard_scan          → Live dashboard UI        │
│  ├─ /api/pair_progress       → Aggregated report JSON   │
│  ├─ /api/scan_status         → Live scan progress       │
│  └─ /api/scan_summary        → Top pairs ranking       │
└─────────────────────────────────────────────────────────┘
                            ↑
                            │ HTTP polling (5 sec)
                            │
┌─────────────────────────────────────────────────────────┐
│  Dashboard UI (templates/dashboard_scan.html)           │
│  ├─ Fetches /api/pair_progress                          │
│  ├─ Fetches /api/scan_status                            │
│  ├─ Chart.js visualization                              │
│  └─ Real-time stats display                             │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  Scan Engine (scan_engine.py)                           │
│  ├─ ThreadPoolExecutor (runs multiple symbols/TF in    │
│  │  parallel)                                            │
│  ├─ Backtest each symbol/timeframe combination          │
│  ├─ Write results to data/sim_scan_results.jsonl        │
│  └─ Background aggregator thread (every 30 sec)         │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│  Aggregator (scripts/aggregate_pair_progress.py)        │
│  ├─ Reads: data/sim_scan_results.jsonl                 │
│  ├─ Aggregates per-pair PnL time series                 │
│  └─ Writes: data/reports/pair_progress.json            │
│            data/reports/pair_progress.jsonl             │
└─────────────────────────────────────────────────────────┘
```

---

## 📋 Data Flow

1. **Scan Launch** (`launch_full_scan_all_pairs.py`)
   - CLI parses symbols, timeframes, strategy
   - Calls `scan_engine.start_scan()` in background thread
   - Returns immediately

2. **Background Scan** (ThreadPoolExecutor in `scan_engine.py`)
   - Fetches OHLCV data for each symbol × timeframe
   - Runs strategy backtest
   - Writes result to `data/sim_scan_results.jsonl`
   - Auto-starts aggregator thread (runs every 30 sec)

3. **Aggregation** (runs every 30 seconds during scan)
   - Reads `data/sim_scan_results.jsonl`
   - Groups results by symbol
   - Creates time series: `[{time: ts, pnl: value}, ...]`
   - Saves to `data/reports/pair_progress.json`

4. **API Serving** (`/api/pair_progress`)
   - Flask loads `data/reports/pair_progress.json`
   - Returns JSON with all pair PnL series
   - Falls back to aggregator if file missing

5. **Frontend Polling** (every 5 seconds)
   - Fetches `/api/pair_progress` and `/api/scan_status`
   - Updates Chart.js line chart
   - Renders top pairs table
   - Displays real-time stats

---

## 🛠️ Usage Scenarios

### Scenario 1: Backtest Single Pair
```bash
python scripts/launch_full_scan_all_pairs.py \
  --max_symbols 1 \
  --timeframes 1h \
  --limit 1000
```
- Scans BTCUSDT@1h for 1000 candles
- Results visible in dashboard immediately

### Scenario 2: Full Market Scan (All Tradable Pairs)
```bash
python scripts/launch_full_scan_all_pairs.py \
  --max_symbols 0 \
  --timeframes 1h,4h,1d \
  --limit 500
```
- Scans ALL pairs × 3 timeframes
- Takes 10-60 minutes depending on symbols
- Dashboard shows progress in real-time

### Scenario 3: Development/Testing (Fast)
```bash
python scripts/launch_full_scan_all_pairs.py \
  --max_symbols 5 \
  --timeframes 1h \
  --limit 100
```
- Quick 5-pair test
- Completes in ~30 seconds
- Good for testing strategy changes

---

## 📊 Dashboard Features

### Live Stats Panel
- **Estado**: Shows if scan is running
- **Tareas**: X completed / Y total tasks
- **Velocidad**: Tasks per minute
- **ETA**: Estimated time to completion
- **Progress Bar**: Visual completion percentage

### Aggregated Stats
- **Total PnL**: Sum of all profitable pairs' PnL
- **Trades Totales**: Count of all trades executed
- **Winrate Global**: Overall win rate across all pairs
- **Pares Analizados**: Count of unique pair-timeframe combos

### Top Pairs Table
- Sortable by PnL, Winrate, or Trade Count
- Shows symbol, timeframe, PnL, trades, winrate
- Top 20 pairs ranked by selected metric

### PnL Evolution Chart
- Line chart of total aggregated PnL over time
- X-axis: Time of analysis
- Y-axis: Total PnL value
- Auto-scales to fit data range

### Timeframe Summary
- Grouped stats by timeframe (1m, 5m, 15m, 1h, 4h, 1d)
- Total PnL per timeframe
- Trade count per timeframe

---

## 🔧 Configuration

### Environment Variables
```bash
# Use testnet (no real trades)
$env:BINANCE_MODE='testnet'

# Disable real API calls (for testing)
$env:DISABLE_BINANCE_API='1'

# Set custom strategy
$env:STRATEGY='converted_weighted'
```

### Scan Parameters
```python
# In scripts/launch_full_scan_all_pairs.py or via CLI:
--max_symbols 100          # Max symbols to scan (0 = all)
--timeframes 1h,4h,1d      # Comma-separated list
--limit 500                # Candles per symbol/timeframe
--use_atr_exits            # Enable ATR-based exits
--leverage 1.0             # Position leverage
--position_size_pct 0.01   # Position size as % of equity
```

### Aggregator Interval
```python
# In scan_engine.py, start_scan() call:
start_aggregator(interval_sec=30)  # Update every 30 seconds
```

---

## 🧪 Testing

### Run Integration Tests
```bash
$env:BINANCE_MODE='testnet'
$env:DISABLE_BINANCE_API='1'
python test_live_pipeline.py
```

**Test Coverage:**
- ✅ Scan launch
- ✅ Result aggregation
- ✅ pair_progress.json generation
- ✅ /api/pair_progress endpoint
- ✅ dashboard_scan.html accessibility

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `app.py` | Flask server + `/api/pair_progress` endpoint |
| `scan_engine.py` | Background scan orchestrator + aggregator |
| `scripts/launch_full_scan_all_pairs.py` | CLI to start scans |
| `scripts/aggregate_pair_progress.py` | Standalone aggregator |
| `templates/dashboard_scan.html` | Live dashboard UI |
| `data/reports/pair_progress.json` | Aggregated results |
| `data/sim_scan_results.jsonl` | Raw scan output (one per line) |
| `test_live_pipeline.py` | Integration tests |

---

## 🚨 Troubleshooting

### Dashboard shows "No data"
1. Verify scan is running: `python scan_engine.py` → `get_state()`
2. Check reports file exists: `data/reports/pair_progress.json`
3. Try manual aggregation: `python scripts/aggregate_pair_progress.py`
4. Reload page in browser (Ctrl+F5)

### Scan takes too long
- Reduce `--max_symbols` (e.g., 10 instead of 100)
- Reduce `--limit` (e.g., 200 instead of 500)
- Use faster timeframes (1h instead of 1d)
- Increase `--throttle_sec` in code (API is slower)

### Flask endpoint returns 404
1. Verify Flask is running: `netstat -ano | find "5000"`
2. Check reports directory exists: `mkdir data\reports` if needed
3. Verify pair_progress.json is readable: `type data\reports\pair_progress.json`

### Character encoding errors in pair_progress.json
- This is expected with non-ASCII pair names (Chinese, emoji, etc.)
- Aggregator uses `ensure_ascii=False` to preserve characters
- Browser/dashboard handles it automatically

---

## 🔮 Future Enhancements

### Coming Soon
- [ ] WebSocket endpoint for push updates (faster than polling)
- [ ] Export aggregated data to CSV
- [ ] Strategy comparison view (multiple strategies side-by-side)
- [ ] Pair filtering and search
- [ ] Email alerts on profitable pairs
- [ ] Historical scan result storage

### Performance Optimizations
- [ ] Move to PostgreSQL (vs JSONL) for faster queries
- [ ] Redis caching for pair_progress.json
- [ ] Distributed scan (multiple machines)
- [ ] Incremental aggregation (append-only updates)

---

## 📞 Support

See `.github/copilot-instructions.md` for AI agent guidance.

For issues or questions:
1. Check `QUICK_START.txt` and `README.md`
2. Review test output: `python test_live_pipeline.py -v`
3. Check Flask logs: `python app.py 2>&1 | Tee flask.log`

---

**Last Updated:** November 15, 2025  
**Status:** ✅ Production Ready
