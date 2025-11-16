"""
Trading Config: $2 USD total, split into $0.20 trades with max leverage
10 trades maximum, each with 20x leverage
"""

# Capital Management
TOTAL_CAPITAL = 2.00  # $2 USD total (REAL TRADING)
TRADE_SIZE = 0.20    # $0.20 per trade
MAX_TRADES = int(TOTAL_CAPITAL / TRADE_SIZE)  # 10 trades

# Leverage & Risk
LEVERAGE = 50  # 50x apalancamiento - MÁXIMO
POSITION_SIZE_PCT = 100  # 100% del trade size

# P&L Management
TARGET_PROFIT_PER_TRADE = 0.02  # $0.02 (10% gain)
MAX_LOSS_PER_TRADE = 0.01      # $0.01 (5% loss = stop loss)

# Trading Parameters
TIMEFRAME = '1h'
UPDATE_INTERVAL = 60  # seconds

# Executor concurrency (number of parallel fetch workers)
# Adjust based on your API limits: 2-4 (conservative), 4-6 (standard), 6+ (premium)
EXEC_CONCURRENCY = 4

# Per-symbol cooldown (seconds) to avoid immediate re-opening or flip-flop
# Default: 5 minutes
PER_SYMBOL_COOLDOWN_SEC = 300

# Top pairs by profitability
PAIRS = [
    'THETAUSDT',
    'ATOMUSDT',
    'XTZUSDT',
    'CRVUSDT',
    'BLZUSDT',
]

STRATEGY = 'strategy_weighted'

# Risk/Reward Metrics
print(f"""
============================================================
             TRADING CONFIGURATION: $2 USD TOTAL
============================================================

CAPITAL MANAGEMENT:
  Total Capital:        ${TOTAL_CAPITAL:.2f}
  Per Trade:            ${TRADE_SIZE:.2f} USD
  Max Trades:           {MAX_TRADES} operaciones
  Current Trades:       (tracked in live)

LEVERAGE & POSITION:
  Leverage:             {LEVERAGE}x
  Real Position/Trade:  ${TRADE_SIZE * LEVERAGE:.2f} USD
  Position Size:        100% of ${TRADE_SIZE:.2f}

PROFIT TARGETS:
  Target Gain/Trade:    ${TARGET_PROFIT_PER_TRADE:.2f} (10% move)
  Max Loss/Trade:       $-{MAX_LOSS_PER_TRADE:.2f} (5% move)
  If Win 10 Trades:     ${TARGET_PROFIT_PER_TRADE * MAX_TRADES:.2f} total profit
  If Lose 5 Trades:     $-{MAX_LOSS_PER_TRADE * 5:.2f} = drawdown

PARES SELECCIONADOS:
  THETA, ATOM, XTZ, CRV, BLZ (top 5 rentables)
  Estrategia: Weighted MA + EMA9 + ATR
  Timeframe: {TIMEFRAME}

EJECUCION:
  Actualizacion: cada {UPDATE_INTERVAL} segundos
  Trades Automaticos: BUY/SELL segun senales
  Cierre Automatico: al alcanzar target o stop

============================================================
""")
