# 🎯 SIMULATOR - Minimal Capital to Millionaire Strategy

## 📊 Quick Start

### 1. Initialize Simulator ($1 USD, 2 positions)
```bash
python scripts/start_sim_minimal.py
```

**Output:**
- ✅ Starts with $1.00 USD
- ✅ Opens 2 top positions (ETHUSDT, BTCUSDT)
- ✅ Uses 80% margin × 50x leverage
- ✅ Ready to grow

### 2. View Live Dashboard
```bash
# Open in browser (Flask server already running):
http://127.0.0.1:5000/dashboard_definitivo
```

**Shows:**
- 💰 Real-time equity
- 📈 P&L tracking
- 📊 Position details
- 🏆 Top pairs performance
- 📍 Active positions with pagination

### 3. Auto-Grow Positions (Optional)
```bash
python scripts/dynamic_position_manager.py
```

**Monitors & Auto-Opens:**
- $1.00  → 2 positions
- $2.00  → 4 positions
- $5.00  → 8 positions
- $10.00 → 16 positions

---

## ⚙️ Configuration

### Simulator Settings (`sim_engine.py`)
```python
INITIAL_CAPITAL = 1.0      # Start with $1
LEVERAGE = 50              # 50x per symbol
MARGIN_RATIO = 0.8         # Use 80% of equity
FEE_RATE = 0.0004          # 0.04% per side
```

### Dynamic Growth (`scripts/dynamic_position_manager.py`)
```python
GROWTH_BRACKETS = {
    1.0: 2,                # $1-2: 2 positions
    2.0: 4,                # $2-5: 4 positions
    5.0: 8,                # $5-10: 8 positions
    10.0: 16,              # $10+: 16 positions
}
```

---

## 📈 Strategy Overview

**Capital**: $1.00 initial
**Leverage**: 50x max per symbol
**Margin per Position**: 80% of available equity
**Position Size**: Auto-calculated based on current equity

### Example Calculations:

**At $1.00 equity:**
- Margin available: $1.00 × 80% = $0.80
- Per position: $0.80 ÷ 2 = $0.40
- Notional (50x): $0.40 × 50 = $20.00
- Effective exposure: $20.00 per pair

**When reaches $2.00:**
- Open 2 more positions (total 4)
- Margin per position: $2.00 × 80% ÷ 4 = $0.40
- Notional per position: $20.00 (consistent)

**When reaches $5.00:**
- Open 4 more positions (total 8)
- Margin per position: $5.00 × 80% ÷ 8 = $0.50
- Notional per position: $25.00

---

## 🎮 Dashboard Features

### KPI Cards
- **💰 Equity**: Current account balance
- **📈 P&L**: Profit/Loss in $ and %
- **📊 Open Positions**: Active trades
- **📋 Total Operations**: All trades executed

### Statistics
- Leverage, Position Size %, Fee Rate
- Winrate %, Avg Win/Loss
- Wins/Losses ratio

### Tables
- **🏆 Top Pairs**: Best performers by PnL
- **📍 Active Positions**: Full table with pagination (50 per page)

### Controls
- 🔄 **Refresh**: Manual update
- 📸 **Snapshot**: Save state
- 🔴 **Reset**: Clear all (careful!)

---

## 💡 Usage Tips

### 1. **Monitor Growth**
- Check dashboard every few minutes
- Watch equity target thresholds ($1 → $2 → $5 → $10)
- New positions auto-open when threshold reached

### 2. **Control Risk**
- Minimum margin ensures capital efficiency
- 50x leverage balanced by small position sizes
- 80% margin rule keeps 20% safety buffer

### 3. **Profit Taking**
- Use "Close" button on dashboard to exit winners
- Alternatively, let winners run for compound growth
- Realize gains → Grow equity → Auto-open more pairs

### 4. **Scaling**
```
$1.00  (START)
  ↓ 10% profit
$1.10 
  ↓ 50% return to $1.10 + profit
$1.65
  ↓ Once $2.00 reached
4 positions open
  ↓ Compound growth
$10.00+
  ↓
16 positions with potentially $1000+ equity
```

---

## 🚀 Running Everything

### Start Flask server (if not already running):
```bash
python app.py
```

### In separate terminal, start simulator:
```bash
python scripts/start_sim_minimal.py
```

### In another terminal (optional), start auto-growth monitor:
```bash
python scripts/dynamic_position_manager.py
```

### View dashboard:
```
http://127.0.0.1:5000/dashboard_definitivo
```

---

## 📊 What You'll See

```
Initial:
  Equity: $0.97 (after fees)
  Positions: ETHUSDT, BTCUSDT
  Leverage: 50x
  Margin: 80%

Growing:
  [If profit → $2.00+]
  Dashboard shows: 4 positions
  Equity compounds with new pairs

Target:
  $1 → $100+ potential through 16-position diversification
```

---

## ⚡ Quick Commands

```bash
# Start everything
python scripts/start_sim_minimal.py && \
python scripts/dynamic_position_manager.py &

# View logs
tail -f data/sim_state.json

# Check equity
python -c "import sim_engine; print(sim_engine.load_state()['equity'])"

# Reset to $1
python -c "import sim_engine; sim_engine.reset_state(1.0)"
```

---

**Good luck! 🎯📈💰**
