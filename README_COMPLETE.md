# Estadísticas & Trading Dashboard - Complete Guide

## 🎯 Proyecto

Un sistema integrado de **monitoreo de PnL**, **backtesting**, **escaneo de estrategias** y **ejecución de trading en vivo** contra Binance Futures, con dashboard web y validación automática.

### Características principales
- **Monitor en tiempo real**: dashboard de consola + snapshots JSONL.
- **Web UI**: Flask API + templates para visualización interactiva.
- **Backtesting**: motor de simulación con soporte ATR exits y posicionamiento por % de equity.
- **Scan Engine**: ThreadPool concurrente que escanea símbolos × timeframes y cachea klines.
- **Live Trading**: ejecución de señales TradingView en Binance Futures (con modo testnet seguro).
- **Validación automática**: CI con strategy validator y unit tests.

---

## 🚀 Quick Start

### 1. Instalación
```bash
git clone <repo>
cd estadisticas
pip install -r requirements.txt
cp .env.example .env
```

### 2. Configurar credenciales (testnet - seguro)
Edita `.env`:
```
BINANCE_API_KEY=<tu_testnet_key>
BINANCE_API_SECRET=<tu_testnet_secret>
BINANCE_MODE=testnet
```

### 3. Ejecutar

**Monitor en consola** (snapshots cada hora):
```bash
python main.py
```

**Web dashboard + API** (http://127.0.0.1:5000):
```bash
python app.py
```

---

## 📊 Arquitectura

```
┌─────────────────────────────────────────────────────────┐
│                    Binance Futures API                   │
└───────────────────┬─────────────────────────────────────┘
                    │
          ┌─────────┴──────────┐
          │                    │
    ┌─────▼──────┐      ┌─────▼──────┐
    │ main.py    │      │  app.py    │
    │ (Monitor)  │      │ (Web UI)   │
    └─────┬──────┘      └─────┬──────┘
          │                    │
    ┌─────▼──────────────────┐ │
    │ data/pnl_snapshots.    │ │
    │ jsonl (histórico)      │ │
    └────────────────────────┘ │
                               │
    ┌──────────────────────────▼────────┐
    │  binance_client.py (wrapper)      │
    │  - futures_klines                 │
    │  - futures_account_trades         │
    │  - futures_position_information   │
    └───────────────────────────────────┘
          │              │              │
    ┌─────▼────┐  ┌──────▼──────┐  ┌──▼──────────┐
    │scan_engine│  │strategy_    │  │sim_engine & │
    │(ThreadPool)  │runner.py    │  │live_executor│
    │           │  │(backtest)   │  │(real/sim)   │
    └─────┬────┘  └──────┬──────┘  └──┬──────────┘
          │               │            │
    data/sim_    data/klines_    strategies/
    scan_results cache/          (user code)
    .jsonl
```

### Componentes clave

| Archivo | Responsabilidad |
|---------|-----------------|
| `main.py` | Loop de monitor + snapshot periódicos |
| `app.py` | Flask API + UI templates |
| `binance_client.py` | Wrapper de python-binance |
| `scan_engine.py` | Scanner concurrente (ThreadPool) + caché |
| `strategy_runner.py` | Backtest + fetch OHLCV |
| `sim_engine.py` | Simulador + estado persistente |
| `live_executor.py` | Ejecución en vivo (multi-TF, multi-symbol) |
| `binance_real_trading.py` | Órdenes reales (HMAC, quantización) |
| `strategies/` | Módulos de estrategia (user code) |
| `scripts/` | Helpers (export CSV, plots, reports) |

---

## 📋 API Endpoints

### PnL & Datos
- `GET /api/pnl` — PnL actual por par
- `GET /api/pnl_history` — Histórico + gráficos
- `GET /api/account_status` — Saldo disponible y posiciones abiertas

### Estrategias & Backtest
- `POST /api/strategy_run` — Ejecutar estrategia en klines
- `POST /api/sim_bulk_run` — Backtest múltiples symbols/timeframes
- `GET /api/sim_positions` — Estado del simulador
- `POST /api/sim_reset` — Reiniciar simulador

### Escaneo
- `GET /api/scan_status` — Estado del scan en progreso
- `GET /api/scan_results` — Resultados del scan
- `POST /api/stop_scan` — Detener scan

### Trading en Vivo
- `POST /api/live_trade/start` — Iniciar executor
- `POST /api/live_trade/stop` — Detener executor
- `GET /api/live_trade/status` — Estado del executor

### TradingView
- `POST /api/tradingview_alert` — Almacenar alertas
- `POST /api/tradingview_webhook` — Ejecutar trades reales

### Exporta
- `GET /download/expanded_csv` — Descargar CSV expandido
- `GET /api/export_csv_filtered` — CSV con filtros (top, points)
- `GET /plot` — Generar plot HTML

---

## 🧪 Testing & Validación

### Validar estrategias
```bash
python scripts/validate_strategies.py
```

### Ejecutar tests unitarios
```bash
python -m unittest discover -v
```

### CI (GitHub Actions)
- `.github/workflows/ci-validate.yml` ejecuta validator + tests en cada PR/push.

---

## 📝 Convenciones & Patrones

### Strategy Contract
Toda estrategia debe exponer `generate_signals(ohlcv)`:
```python
def generate_signals(ohlcv):
    # ohlcv: list of {ts, open, high, low, close, volume}
    # return: ['buy'|'sell'|'']  o  {'signals': [...], 'atr': [...]}
    signals = [''] * len(ohlcv)
    # ... lógica ...
    return signals
```

### Data Storage
- Snapshots: `data/pnl_snapshots.jsonl` (one JSON per line)
- Resultados scan: `data/sim_scan_results.jsonl`
- Trades reales: `data/binance_real_trades.jsonl`

### Environment
```
BINANCE_MODE=testnet          # testnet (safe) o mainnet (money)
BINANCE_API_KEY=...
BINANCE_API_SECRET=...
LEVERAGE=50
TRADE_SIZE=0.20
TOP_N=50
```

---

## 🔒 Seguridad

1. **Siempre usar `BINANCE_MODE=testnet` en desarrollo.**
2. **Nunca commitear `.env` con claves reales.**
3. **Mockear `requests` + `binance_client` en tests antes de cambiar lógica de órdenes.**
4. **Validar cambios en testnet endpoint antes de mainnet.**
5. **Loguear todas las órdenes reales en `data/binance_real_trades.jsonl`.**

---

## 📚 Recursos

- **AI Agent Guide**: `.github/copilot-instructions.md`
- **Setup Development**: `.env.example`
- **Validator**: `scripts/validate_strategies.py`
- **Unit Tests**: `tests/`
- **Trading Config**: `trading_config.py`

---

## 🤝 Contribuir

1. Crear rama desde `main`
2. Escribir/actualizar estrategias en `strategies/`
3. Ejecutar `python scripts/validate_strategies.py`
4. Ejecutar `python -m unittest discover -v`
5. Commit y PR (CI validará automáticamente)

---

## 📧 Soporte

Ver `.github/copilot-instructions.md` para guía completa de AI agents.
