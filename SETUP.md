# Development Setup Guide

## Prerequisites
- Python 3.8+ (recommend 3.10+)
- pip (included with Python)
- Git (for version control)
- Binance account + testnet keys (for development)

---

## Step 1: Get Binance Testnet Keys

### Create Binance Account
1. Go to https://www.binance.com/register
2. Complete email verification and 2FA setup

### Enable Futures Testnet
1. Go to https://testnet.binancefuture.com
2. Use same credentials as main account
3. Copy **API Key** and **Secret Key** from Profile → API Keys

### (Optional) Create Separate Testnet Keys
1. Binance Testnet portal → Create New Key
2. Set permissions: "Enable Futures Trading"
3. Copy key and secret immediately

---

## Step 2: Clone Repository

```bash
git clone https://github.com/your-org/estadisticas.git
cd estadisticas
```

---

## Step 3: Create Virtual Environment (Optional but Recommended)

### Windows PowerShell
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

---

## Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Step 5: Configure Environment

Copy `.env.example` to `.env`:
```bash
cp .env.example .env  # macOS/Linux
copy .env.example .env  # Windows
```

Edit `.env` with your testnet credentials:
```
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_secret
BINANCE_MODE=testnet
```

---

## Step 6: Verify Installation

### Run validator
```bash
python scripts/validate_strategies.py
```

### Run tests
```bash
python -m unittest discover -v
```

Both should pass without errors.

---

## Step 7: Start Development

### Terminal 1: Monitor (Console Dashboard)
```bash
python main.py
```

### Terminal 2: Web Dashboard (in same directory)
```bash
python app.py
```

Open http://127.0.0.1:5000 in browser.

---

## Common Commands

| Command | Purpose |
|---------|---------|
| `python main.py` | Start console monitor + snapshots |
| `python app.py` | Start Flask web dashboard |
| `python scripts/validate_strategies.py` | Validate all strategies |
| `python -m unittest discover -v` | Run unit tests |
| `python scripts/download_dashboard_data.py` | Export data (CSV/JSON) |
| `python scripts/export_csv_expanded.py` | Generate expanded CSV |
| `python scripts/plot_pnl.py` | Generate PnL plot HTML |

---

## Project Structure

```
estadisticas/
├── main.py                    # Console monitor
├── app.py                     # Flask web app
├── requirements.txt           # Dependencies
├── .env.example               # Template (copy to .env)
├── .github/
│   ├── copilot-instructions.md
│   └── workflows/
│       └── ci-validate.yml    # CI/CD
├── strategies/
│   └── converted_weighted.py  # Example strategy
├── scripts/
│   ├── validate_strategies.py
│   ├── download_dashboard_data.py
│   ├── export_csv_expanded.py
│   └── plot_pnl.py
├── tests/
│   └── test_binance_real_trading.py
├── data/
│   ├── pnl_snapshots.jsonl    # Historical PnL
│   ├── sim_scan_results.jsonl # Scan results
│   ├── klines_cache/          # Cached OHLCV data
│   └── exports/               # Exported dashboards
└── templates/                 # Web UI
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'binance'"
```bash
pip install python-binance
```

### "Binance API error: Invalid API key"
- Check `.env` has correct `BINANCE_API_KEY` and `BINANCE_API_SECRET`
- Ensure `BINANCE_MODE=testnet`
- Testnet keys are separate from mainnet

### "Port 5000 already in use"
```bash
# Kill process on port 5000 (Windows PowerShell)
Stop-Process -Id (Get-NetTCPConnection -LocalPort 5000).OwningProcess -Force

# Or use different port
python app.py --port 5001
```

### "ConnectionError: Failed to establish connection"
- Check internet connection
- Binance API might be down (check status.binance.com)
- Try testnet directly: https://testnet.binancefuture.com

---

## Next Steps

1. **Write a Strategy**: See `.github/copilot-instructions.md` strategy boilerplate
2. **Backtest It**: Use `/api/sim_bulk_run` or `scripts/simulate_strategy.py`
3. **Deploy**: See ROADMAP.md Phase 5 for containerization

---

## Resources

- **Binance Testnet**: https://testnet.binancefuture.com
- **Binance API Docs**: https://binance-docs.github.io/apidocs/futures/en/
- **Python Binance**: https://python-binance.readthedocs.io/
- **Project Guide**: README_COMPLETE.md
- **AI Agent Guide**: .github/copilot-instructions.md
