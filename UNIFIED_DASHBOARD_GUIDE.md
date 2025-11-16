## 🎯 Unified Trading Dashboard — Complete User Guide

Welcome to your **all-in-one trading control center**. This unified dashboard consolidates backtesting, live trading, and signal selection into a single, practical interface.

---

## 📋 **Quick Start**

### Launch the Dashboard
```powershell
python launch_dashboard.py
# Opens at http://localhost:5000/dashboard
```

The dashboard will:
- ✅ Start Flask on port 5000
- ✅ Open your default browser to `/dashboard`
- ✅ Display real-time trading stats and controls

### Access Points
- **Main unified dashboard**: `http://localhost:5000/dashboard`
- **Individual pages** (still available):
  - Backtest: `/backtest`
  - Live Runs: `/live_runs`
  - Selector: `/selector`
  - Classic live minute view: `/dashboard_live_minute`

---

## 🎨 **Dashboard Layout**

```
┌─────────────────────────────────────────────────────────────────┐
│ SIDEBAR (Left)          │      MAIN CONTENT (Right)            │
├─────────────────────────┼─────────────────────────────────────────┤
│                         │  ⚡ Trading Dashboard — Unified Control │
│  ⚡ Trading Control     │  📊 Backtest | 🚀 Live | 🎯 Selector   │
│                         │                                        │
│ System Status           │  [Stats Cards]                        │
│ ├─ Equity: $100.00      │  Equity | PnL | Positions | Trades   │
│ ├─ Positions: 3         │                                        │
│                         │  [Tab Content]                        │
│ Quick Actions           │  ┌─ Backtest Form  / Results List    │
│ ├─ 📊 Backtest          │  ├─ Live Run Form  / Active Runs      │
│ ├─ 🚀 Live Runs         │  └─ Selector Form / Active Selector   │
│ ├─ 🎯 Selector          │                                        │
│ └─ 🔄 Reset Sim         │  [Live Logs - if run selected]       │
│                         │                                        │
│ Auto Refresh            │                                        │
│ ├─ Interval: 5s         │                                        │
│                         │                                        │
│ Active Runs             │                                        │
│ ├─ Run 1 (started 5min) │                                        │
│ ├─ Run 2 (started 2min) │                                        │
└─────────────────────────┴─────────────────────────────────────────┘
```

### **Key Sections**

#### 🔲 **Header**
- **Title** with tabs to switch between Backtest, Live Runs, and Selector
- **Real-time stats**: Equity, Total PnL, Active Positions, Total Trades
- **System status** (time + connection indicator)

#### 📍 **Left Sidebar**
- **System Status**: Current equity and position count
- **Quick Action Buttons**: Jump to any tab or reset simulator
- **Auto-Refresh Control**: Set polling interval (1–60 seconds)
- **Active Runs List**: Quick view of running trades/backtests

#### 📊 **Content Tabs**

---

## 🔄 **Tab 1: Backtest**

**Purpose**: Backtest a strategy across multiple pairs and timeframes

### Form Fields
| Field | Purpose | Example |
|-------|---------|---------|
| **Symbols** | Pairs to test (csv or "ALL") | `BTCUSDT,ETHUSDT` or `ALL` |
| **Timeframes** | Candle sizes (csv) | `1h,4h,1d` |
| **Strategy** | Strategy name | `strategy_weighted` |
| **Max Symbols** | Limit # of symbols (0 = all) | `10` |

### Workflow
1. **Fill form** with desired parameters
2. **Click "▶️ Start Backtest"** — runs asynchronously
3. **View results** in "Recent Backtests" list (auto-updates every 10s)
4. Click a backtest to **view detailed results** (date, results URL)

### Example: Quick BTC Test
```
Symbols:     BTCUSDT
Timeframes:  1h,4h
Strategy:    strategy_weighted
Max Symbols: 1
→ Click "▶️ Start Backtest"
```

---

## 🚀 **Tab 2: Live Runs**

**Purpose**: Run live (paper) trading on real-time data with **automatic equity top-up**

### Form Fields
| Field | Purpose | Example | Notes |
|-------|---------|---------|-------|
| **Symbols** | Pairs to trade (csv or "ALL") | `BTCUSDT,ETHUSDT` | - |
| **Timeframes** | Update frequency | `1m,5m,15m` | - |
| **Strategy** | Signal generator | `strategy_weighted` | - |
| **Leverage** | Position multiplier (max 50) | `20` | Capped at 50x |
| **Initial Equity** | Starting capital ($) | `100` | - |
| **Concurrent Trades** | Max simultaneous trades (N) | `3` | **Triggers auto-topup** |
| **Auto Top-up** | Auto-adjust equity for N trades | ☑️ | If enabled: equity = min_margin × N |

### Automatic Equity Top-Up
When **"Auto Top-up"** is enabled:
- Dashboard calculates: `required_equity = min_margin_per_trade × concurrent_trades`
- If your initial equity < required, it's **auto-increased** at start time
- Ensures you always have margin for N simultaneous trades

**Example**:
```
Initial Equity:    $50
Concurrent Trades: 5
Min Margin/Trade:  $20 (from config)
Auto Top-up:       ☑️ Enabled

Result: Equity auto-increased to $100 ($20 × 5)
```

### Workflow
1. **Fill form** with trading parameters
2. **Click "🚀 Start Live Run"** — spawns isolated worker process
3. **Active Runs list** updates automatically (auto-refresh every 5s)
4. **View logs**: Click "📋 Logs" button → opens real-time log viewer (Socket.IO)
5. **Monitor equity/PnL**: Check header stats (auto-refresh 5s)
6. **Stop run**: Click "⏹️ Stop" button when done

### Real-Time Log Viewer
- **Live tail** of `data/live_runs/<run_id>/live_exec.log`
- **Color-coded output** (info, error, success)
- **Auto-scroll** to show latest lines
- Click "📋 Logs" on any active run to start tailing

### Example: Paper Trade ETH+BTC (3 concurrent)
```
Symbols:           ETHUSDT,BTCUSDT
Timeframes:        5m
Strategy:          strategy_weighted
Leverage:          25x
Initial Equity:    $100
Concurrent Trades: 3
Auto Top-up:       ☑️ Enabled (sets equity = $60 if needed)
→ Click "🚀 Start Live Run"
→ Active run appears in list within 2 seconds
→ Click "📋 Logs" to watch trades execute in real-time
```

---

## 🎯 **Tab 3: Selector**

**Purpose**: Run multiple signal generators simultaneously with **enforced 50x leverage** and **minimum margin**

### Form Fields
| Field | Purpose | Example |
|-------|---------|---------|
| **Signal Names** | Comma-separated signal names | `raptor,breakout,macd` |
| **Symbols** | Pairs to test (csv or "ALL") | `BTCUSDT,ETHUSDT` |
| **Timeframes** | Candle sizes | `1m,5m,15m` |
| **Target Leverage** | Desired leverage (auto-capped at 50) | `50` |
| **Min Margin/Trade** | Required margin per trade ($) | `10` |
| **Auto Top-up** | Enable auto equity adjustment | ☑️ Enabled (default) |

### Key Constraints
- **Leverage capped at 50x** automatically (enforced in UI and API)
- **Auto top-up enabled by default** for safety
- **Min margin ensures** you won't run out of capital for N trades

### Workflow
1. **List signals** you want to run (e.g., `raptor,breakout`)
2. **Set symbols, timeframes, leverage**
3. **Click "🎯 Run Selector"** → spawns multi-signal run
4. **Active Selector Runs** updated in right panel
5. **Monitor** via Live Runs list and logs

### Example: Test 3 Signals @ 50x Leverage
```
Signal Names:  raptor,breakout,macd
Symbols:       BTCUSDT,ETHUSDT,BNBUSDT
Timeframes:    1m
Target Lev:    50 (auto-capped)
Min Margin:    $5
Auto Top-up:   ☑️ Enabled
→ Click "🎯 Run Selector"
→ Monitor in Live Runs tab + logs
```

---

## 📊 **System Status & Controls**

### **Header Stats** (Real-Time Auto-Refresh)
- **Equity**: Current account balance
- **Total PnL**: Profit/loss since session start (green if positive, red if negative)
- **Positions**: Number of open trades
- **Trades**: Total completed trades

### **Sidebar Quick Controls**
1. **System Status Card**
   - Displays current equity and active positions
   - Updated every 5 seconds

2. **Quick Action Buttons**
   - **📊 Backtest**: Jump to Backtest tab
   - **🚀 Live Runs**: Jump to Live Runs tab
   - **🎯 Selector**: Jump to Selector tab
   - **🔄 Reset Sim**: Reset simulator to default $2 USD (with confirmation)

3. **Auto-Refresh Control**
   - Set polling interval (default: 5 seconds)
   - Range: 1–60 seconds
   - Controls stats, runs list, and results updates

4. **Active Runs List**
   - Shows all running backtests and live trades
   - Displays start time, status
   - Quick access to Logs and Stop buttons

---

## 🔧 **Common Workflows**

### **Workflow 1: Quick BTC Backtest**
1. Click **"📊 Backtest"** tab
2. Set `Symbols: BTCUSDT`, `Timeframes: 1h`
3. Leave other fields as default
4. Click **"▶️ Start Backtest"**
5. Wait 10–30 seconds for results to appear

### **Workflow 2: Live Trade 3 Pairs Concurrently**
1. Click **"🚀 Live Runs"** tab
2. Set:
   - `Symbols: BTCUSDT,ETHUSDT,BNBUSDT`
   - `Timeframes: 5m`
   - `Concurrent Trades: 3`
   - `Auto Top-up: ☑️ Enabled`
3. Click **"🚀 Start Live Run"**
4. Click **"📋 Logs"** to watch trades execute
5. Monitor **header stats** for equity changes

### **Workflow 3: Test Multiple Signals**
1. Click **"🎯 Selector"** tab
2. Set:
   - `Signal Names: raptor,breakout,macd`
   - `Symbols: BTCUSDT,ETHUSDT`
   - `Timeframes: 1m,5m`
   - `Target Leverage: 50`
   - `Auto Top-up: ☑️ Enabled`
3. Click **"🎯 Run Selector"**
4. Monitor results in **Live Runs list**

### **Workflow 4: Monitor Running Trade + Reset**
1. **Live trade running?** → Click **"📋 Logs"** to tail
2. **Check equity**: Look at **header stats** (auto-updates)
3. **Done trading?** → Click **"⏹️ Stop"** button
4. **Start fresh?** → Click **"🔄 Reset Sim"** in sidebar (default $2 USD)

---

## 🎛️ **Advanced Configuration**

### Adjusting Auto-Refresh Speed
- **Slower** (better for stable networks): Set to `10–15` seconds
- **Faster** (more responsive): Set to `3–5` seconds
- **Default**: 5 seconds

### Auto Top-Up Logic
**When enabled:**
- Calculates: `required_equity = min_margin × concurrent_trades`
- If actual equity < required, adds difference
- Ensures margin for all concurrent trades

**When disabled:**
- Uses your initial equity as-is
- Risk: May run out of margin mid-trade

### Leverage Cap (Selector)
- **Always capped at 50x** (enforced by trading_config.LEVERAGE)
- Input field caps UI at 50; API re-validates
- Prevents over-leverage errors

---

## 📈 **Understanding the Display**

### Active Runs Card
```
Run ID: run_2025_1116_001
Started: 2025-11-16 18:05
[📋 Logs] [⏹️ Stop]
```
- Shows per-run metadata
- **Logs** button opens real-time tail
- **Stop** button terminates run gracefully

### Live Log Viewer
```
[18:05:42] INFO: Starting live execution for ['BTCUSDT', 'ETHUSDT']
[18:05:43] BUY signal on BTCUSDT @ $50,123
[18:05:44] SELL signal closed ETHUSDT, +$12.34 PnL
[18:05:45] INFO: No signals for 15s
```
- Real-time stream from worker log file
- Scroll to see full history
- Close by clicking elsewhere or stop run

---

## 🚨 **Troubleshooting**

### Dashboard Won't Load
- **Check**: Is `python launch_dashboard.py` running?
- **Fix**: Restart dashboard, check port 5000 isn't in use

### No Data in Stats
- **Check**: Are backtests/runs starting correctly?
- **Fix**: Check browser console for errors; restart dashboard

### Run Doesn't Start
- **Check**: Are parameters valid? (symbols exist, leverage ≤ 50, etc.)
- **Fix**: Review error message in alert; simplify form inputs

### Real-Time Logs Not Updating
- **Check**: Is Socket.IO connected? (No errors in console)
- **Fix**: Click "📋 Logs" again, refresh browser, restart dashboard

### Equity Not Auto-Topping Up
- **Check**: Is "Auto Top-up" checkbox enabled?
- **Fix**: Re-check checkbox before starting run; verify min_margin is reasonable

---

## 📝 **Keyboard Shortcuts**

| Shortcut | Action |
|----------|--------|
| `Tab` key between fields | Navigate form inputs |
| `Enter` in text field | Submit form (same as button click) |
| `Ctrl+R` | Refresh page |

---

## 🎬 **Example: Complete Trade Session**

```
1. Open dashboard:   http://localhost:5000/dashboard ✓
2. Reset simulator:  Click "🔄 Reset Sim" in sidebar (→ $2 USD)
3. Start backtest:
   - Tab: Backtest
   - Symbols: BTCUSDT,ETHUSDT
   - Timeframes: 1h
   - Click "▶️ Start Backtest" → runs in background
4. Start live run:
   - Tab: Live Runs
   - Symbols: BTCUSDT
   - Timeframes: 5m
   - Concurrent Trades: 2
   - Auto Top-up: ☑️
   - Click "🚀 Start Live Run" → worker spawns
5. Monitor:
   - Watch header stats update (every 5s)
   - Click "📋 Logs" to see trades execute
   - Active runs list shows both backtest + live run
6. Stop when done:
   - Click "⏹️ Stop" on live run
   - Backtest auto-finishes, results shown
7. Review results:
   - Check final equity, PnL, positions in header
   - Click individual runs for detailed state
```

---

## 🔗 **API Reference** (For Advanced Users)

All dashboard forms call REST APIs:

### Backtest
- `POST /api/backtest/start` — Start backtest
- `GET /api/backtest/list` — List all backtests
- `GET /api/backtest/<run_id>/results` — Fetch results

### Live Runs
- `POST /api/live_runs/start` — Start live run (auto-topup applied here)
- `POST /api/live_runs/stop` — Stop run
- `GET /api/live_runs/list` — List active/recent runs
- `GET /api/live_runs/<run_id>/status` — Get run status
- `GET /api/live_runs/<run_id>/logs` — Fetch log file
- `GET /api/live_runs/<run_id>/state` — Fetch sim state (equity, positions, trades)

### System
- `GET /api/state` — Get current simulator state (equity, positions, trades, PnL)
- `POST /api/simulator/reset` — Reset to default $2 USD

---

## 📞 **Support & Feedback**

- **Logs location**: `data/live_exec.log` (per-run), `data/live_runs/<run_id>/live_exec.log`
- **State file**: `data/sim_state.json` (current equity, trades, positions)
- **Config**: `trading_config.py` (leverage cap, leverage, trade size, etc.)

---

**Happy trading! 🚀**

Unified Dashboard v1.0 — Automated, Detailed, Practical, Ordered.
