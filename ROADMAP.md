# 📋 Project Roadmap & Checklist

## Phase 1: Foundation ✅
- [x] Core monitoring (main.py) + snapshots
- [x] Flask API + web templates
- [x] Binance client wrapper
- [x] Strategy validator
- [x] Unit tests (binance_real_trading)
- [x] CI workflow
- [x] Documentation (copilot-instructions.md)

## Phase 2: Enhanced Features ✅ / In Progress
- [x] Dashboard data downloader script (`scripts/download_dashboard_data.py`)
- [x] Full-scan orchestration (`scripts/launch_full_scan_all_pairs.py`)
- [x] Per-pair aggregation (`scripts/aggregate_pair_progress.py`)
- [x] Live dashboard with real-time polling (`/api/pair_progress` endpoint + `templates/dashboard_scan.html`)
- [x] Background aggregator thread in scan_engine (updates every 30 seconds during scans)
- [ ] Advanced export formats (Parquet, SQLite)
- [ ] Real-time WebSocket updates (faster than polling)
- [ ] Performance metrics dashboard
- [ ] Strategy performance leaderboard

## Phase 3: Live Trading Safety
- [ ] Risk management API (max loss limit, position sizing)
- [ ] Trade approval workflow (human-in-the-loop)
- [ ] Webhook signature verification
- [ ] Rate limiting per symbol
- [ ] Circuit breaker (auto-stop on X consecutive losses)

## Phase 4: Advanced Analytics
- [ ] Drawdown analysis
- [ ] Sharpe ratio calculation
- [ ] Monte Carlo simulations
- [ ] Walk-forward optimization
- [ ] Strategy correlation matrix

## Phase 5: DevOps & Scalability
- [ ] Docker containerization
- [ ] Kubernetes deployment config
- [ ] PostgreSQL data warehouse (vs JSONL)
- [ ] Redis caching layer
- [ ] Distributed scan engine (multiple workers)

---

## 📌 Current Sprint Tasks

### Data Export & Visualization
- [ ] Create dashboard data downloader (`scripts/download_dashboard_data.py`)
  - Export PnL history as CSV, JSON, Parquet
  - Export scan results with filters
  - Create sample dashboards (Google Sheets, Tableau compatible)
- [ ] Add real-time chart updates via WebSocket
- [ ] Create performance comparison view (strategy vs benchmark)

### Documentation
- [ ] Add step-by-step guide for obtaining Binance testnet keys
- [ ] Create troubleshooting guide
- [ ] Add architecture diagrams (ascii art)
- [ ] Document API response examples

### Code Quality
- [ ] Add more test coverage (process_tradingview_signal paths)
- [ ] Add type hints to core modules
- [ ] Create pre-commit hooks (linter, formatter)
- [ ] Add docstrings to all public functions

### Performance
- [ ] Profile scan_engine for bottlenecks
- [ ] Optimize kline cache lookup
- [ ] Implement background job queue for long-running tasks
- [ ] Add metrics collection (execution time, API calls)

---

## 🎯 Success Criteria

- [ ] All strategies pass validator
- [ ] 100% test coverage for binance_real_trading
- [ ] CI passes on all PRs
- [ ] Dashboard loads in < 2 seconds
- [ ] Scans complete with < 1% API error rate
- [ ] Live trading executes within 100ms of signal

---

## 🔗 Dependencies

| Task | Blocks |
|------|--------|
| Dashboard downloader | Phase 2 demos |
| WebSocket updates | Real-time features |
| Risk management API | Live trading approval |
| Docker setup | Phase 5 deployment |

---

## 📞 Questions/Decisions Needed

1. **Data Storage**: Continue with JSONL or migrate to SQLite/PostgreSQL?
2. **Real-time Updates**: WebSocket vs Server-Sent Events?
3. **Dashboard**: Build custom or use Grafana/Metabase?
4. **Backtesting**: Include walk-forward validation in core?
5. **Risk Limits**: Per-symbol or account-wide?
