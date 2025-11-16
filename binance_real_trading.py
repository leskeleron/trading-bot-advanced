"""
Binance Real Trading Module
Execute trades directly on Binance Futures using API credentials
"""

import requests
import json
import time
import hmac
import hashlib
from datetime import datetime
import logging
import os
from dotenv import load_dotenv
import binance_client

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load credentials from .env file (SECURE)
BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '').strip()
BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET', '').strip()
USE_TESTNET = os.getenv('BINANCE_MODE', 'testnet').lower() == 'testnet'

# Load trading configuration from .env
LEVERAGE = int(os.getenv('LEVERAGE', 50))
TP_PERCENT = float(os.getenv('TP_PERCENT', 10))
SL_PERCENT = float(os.getenv('SL_PERCENT', 5))
MAX_POSITION_USD = float(os.getenv('MAX_POSITION_USD', 2))

# Endpoints
BINANCE_TESTNET_URL = "https://testnet.binancefuture.com"  # Para pruebas SEGURAS
BINANCE_MAINNET_URL = "https://fapi.binance.com"  # Para REAL (CUIDADO!)

# Set base URL based on mode
BINANCE_BASE_URL = BINANCE_TESTNET_URL if USE_TESTNET else BINANCE_MAINNET_URL

# Test/dev override: set DISABLE_BINANCE_API=1 to prevent any network calls (useful in CI/tests)
DISABLE_BINANCE_API = os.getenv('DISABLE_BINANCE_API', '0') == '1'

# Configuración de riesgo (cargada desde .env)
TRADE_CONFIG = {
    "leverage": LEVERAGE,
    "position_mode": "One-way",
    "margin_type": "Cross",
    "max_position_size_usd": MAX_POSITION_USD,
    "take_profit_percent": TP_PERCENT,
    "stop_loss_percent": SL_PERCENT,
}

def generate_signature(params, secret):
    """Generate HMAC SHA256 signature for Binance API"""
    query_string = "&".join([f"{k}={v}" for k, v in params.items()])
    signature = hmac.new(
        secret.encode(),
        query_string.encode(),
        hashlib.sha256
    ).hexdigest()
    return signature

def make_binance_request(method, endpoint, params=None):
    """Make authenticated request to Binance Futures API"""
    # Allow tests/CI to disable actual network calls
    if DISABLE_BINANCE_API:
        return {'status': 'error', 'message': 'Binance API disabled by DISABLE_BINANCE_API'}

    if not BINANCE_API_KEY or BINANCE_API_KEY == "TU_API_KEY_AQUI":
        return {'status': 'error', 'message': 'Binance API credentials not configured'}
    
    url = f"{BINANCE_BASE_URL}{endpoint}"
    
    # Add timestamp and signature
    if params is None:
        params = {}
    
    params['timestamp'] = int(time.time() * 1000)
    params['recvWindow'] = 5000
    
    signature = generate_signature(params, BINANCE_API_SECRET)
    params['signature'] = signature
    
    headers = {
        'X-MBX-APIKEY': BINANCE_API_KEY,
        'Content-Type': 'application/json'
    }
    
    try:
        if method.upper() == 'GET':
            response = requests.get(url, params=params, headers=headers, timeout=10)
        elif method.upper() == 'POST':
            response = requests.post(url, params=params, headers=headers, timeout=10)
        else:
            return {'status': 'error', 'message': 'Invalid HTTP method'}
        
        data = response.json()
        
        if response.status_code in [200, 201]:
            return {'status': 'ok', 'data': data}
        else:
            error_msg = data.get('msg', response.text) if isinstance(data, dict) else response.text
            logger.error(f"Binance API error: {error_msg}")
            return {'status': 'error', 'message': error_msg, 'details': data}
    
    except Exception as e:
        logger.error(f"Request error: {e}")
        return {'status': 'error', 'message': str(e)}

def set_leverage(symbol, leverage):
    """Set leverage for a trading pair"""
    params = {
        'symbol': symbol,
        'leverage': leverage
    }
    return make_binance_request('POST', '/fapi/v1/leverage', params)

def set_margin_type(symbol, margin_type='CROSSED'):
    """Set margin type (ISOLATED or CROSSED)"""
    params = {
        'symbol': symbol,
        'marginType': margin_type
    }
    return make_binance_request('POST', '/fapi/v1/marginType', params)


def _get_symbol_info(symbol):
    """Get symbol info from public exchangeInfo endpoint (tickSize, minNotional, filters)"""
    try:
        url = f"{BINANCE_BASE_URL}/fapi/v1/exchangeInfo"
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        info = r.json()
        for s in info.get('symbols', []):
            if s.get('symbol') == symbol:
                return s
    except Exception as e:
        logger.debug(f"Could not fetch exchangeInfo: {e}")
    return None


def _quantize_price(price, tick_size):
    """Round a price to the tick size decimals."""
    try:
        tick = float(tick_size)
        if tick <= 0:
            return round(price, 8)
        # number of decimals
        import math
        decimals = max(0, int(round(-math.log10(tick)))) if tick < 1 else 0
        # floor to avoid placing a TP above allowed precision
        factor = 10 ** decimals
        q = math.floor(price * factor) / factor
        return round(q, decimals)
    except Exception:
        return round(price, 8)

def get_account_info():
    """Get account information"""
    return make_binance_request('GET', '/fapi/v2/account')


def get_available_margin():
    """Return an estimate of available margin/wallet balance for new positions."""
    try:
        res = get_account_info()
        if res.get('status') != 'ok':
            return None
        data = res.get('data', {})
        # try common fields
        avail = data.get('availableBalance') or data.get('availableWithdrawBalance') or data.get('maxWithdrawAmount')
        if avail is not None:
            try:
                return float(avail)
            except Exception:
                pass
        # fallback to walletBalance or totalWalletBalance
        for f in ('walletBalance', 'totalWalletBalance', 'availableBalance'):
            v = data.get(f)
            if v is not None:
                try:
                    return float(v)
                except Exception:
                    pass
    except Exception as e:
        logger.debug(f"Could not fetch account margin: {e}")
    return None

def get_open_positions():
    """Get all open positions"""
    result = get_account_info()
    if result['status'] == 'ok':
        positions = result['data'].get('positions', [])
        # Filter only open positions
        open_pos = [p for p in positions if float(p.get('positionAmt', 0)) != 0]
        return {'status': 'ok', 'positions': open_pos}
    return result

def create_market_order(symbol, side, quantity):
    """
    Create a market order (BUY or SELL)
    symbol: e.g., "BTCUSDT"
    side: "BUY" or "SELL"
    quantity: amount of contracts
    """
    params = {
        'symbol': symbol,
        'side': side.upper(),
        'type': 'MARKET',
        'quantity': quantity
    }
    
    logger.info(f"Creating {side.upper()} order: {quantity} {symbol}")
    result = make_binance_request('POST', '/fapi/v1/order', params)
    
    if result['status'] == 'ok':
        logger.info(f"✅ Order created: {result['data']}")
    else:
        logger.error(f"Order failed: {result}")
    
    return result

def place_order_with_stops(symbol, side, quantity, entry_price, tp_percent, sl_percent):
    """
    Create order with take profit and stop loss
    """
    # Ensure leverage and margin type are set
    try:
        set_leverage(symbol, TRADE_CONFIG.get('leverage', LEVERAGE))
    except Exception:
        pass
    try:
        set_margin_type(symbol, TRADE_CONFIG.get('margin_type', 'CROSSED'))
    except Exception:
        pass

    # First, create the main entry order
    entry_result = create_market_order(symbol, side, quantity)
    
    if entry_result['status'] != 'ok':
        return entry_result
    
    # Calculate TP and SL prices
    if side.upper() == 'BUY':
        tp_price = entry_price * (1 + tp_percent / 100)
        sl_price = entry_price * (1 - sl_percent / 100)
    else:
        tp_price = entry_price * (1 - tp_percent / 100)
        sl_price = entry_price * (1 + sl_percent / 100)
    
    # Try to quantize TP/SL prices according to tickSize
    try:
        s_info = _get_symbol_info(symbol)
        tick = None
        if s_info:
            for f in s_info.get('filters', []):
                if f.get('filterType') == 'PRICE_FILTER':
                    tick = f.get('tickSize')
                    break
        if tick:
            tp_price = _quantize_price(tp_price, tick)
            sl_price = _quantize_price(sl_price, tick)
    except Exception:
        pass

    # Create TP order as TAKE_PROFIT_MARKET using closePosition where supported
    tp_params = {
        'symbol': symbol,
        'side': 'SELL' if side.upper() == 'BUY' else 'BUY',
        'type': 'TAKE_PROFIT_MARKET',
        'stopPrice': tp_price,
        'closePosition': True
    }
    make_binance_request('POST', '/fapi/v1/order', tp_params)

    # Create SL order as STOP_MARKET using closePosition
    sl_params = {
        'symbol': symbol,
        'side': 'SELL' if side.upper() == 'BUY' else 'BUY',
        'type': 'STOP_MARKET',
        'stopPrice': sl_price,
        'closePosition': True
    }
    make_binance_request('POST', '/fapi/v1/order', sl_params)
    
    return {
        'status': 'ok',
        'message': f'{side.upper()} order placed with TP and SL',
        'entry': entry_result['data'],
        'tp_price': tp_price,
        'sl_price': sl_price
    }

def close_position(symbol, quantity):
    """Close an open position"""
    result = get_open_positions()
    if result['status'] == 'ok':
        position = next((p for p in result['positions'] if p['symbol'] == symbol), None)
        if position:
            pos_amt = float(position['positionAmt'])
            side = 'SELL' if pos_amt > 0 else 'BUY'
            return create_market_order(symbol, side, abs(quantity))
    return {'status': 'error', 'message': f'Position {symbol} not found'}

def process_tradingview_signal(signal_data):
    """
    Process TradingView signal and execute on Binance
    signal_data: parsed signal from TradingView webhook
    """
    logger.info(f"Processing signal: {signal_data}")

    symbol = signal_data.get('symbol')
    action = signal_data.get('action', '').upper()
    entry_price = float(signal_data.get('trigger_price', 0))
    # amount: number of contracts OR 0 to signal "auto-size"
    quantity = float(signal_data.get('amount', 0) or 0)

    if not symbol or action not in ['BUY', 'SELL']:
        return {'status': 'error', 'message': f'Invalid signal: {signal_data}'}

    try:
        # --- Ensure symbol is among top-N profitable pairs ---
        try:
            top_n = int(os.getenv('TOP_N', '50'))
            local_api = os.getenv('LOCAL_API_URL', 'http://127.0.0.1:5000')
            r = requests.get(f"{local_api}/api/pnl_history?top={top_n}", timeout=5)
            allowed = False
            if r.status_code == 200:
                jl = r.json()
                pairs = [pp.get('symbol') for pp in jl.get('pairs', [])]
                allowed = symbol in pairs
            if not allowed:
                logger.info(f"Signal for {symbol} ignored: not in top-{top_n} profitable list")
                return {'status': 'skipped', 'message': f'{symbol} not in top-{top_n} list'}
        except Exception as e:
            logger.debug(f"Could not fetch top pairs: {e}")

        # --- Skip if there's already an open position for this symbol ---
        try:
            open_pos = get_open_positions()
            if open_pos.get('status') == 'ok':
                for p in open_pos.get('positions', []):
                    if p.get('symbol') == symbol and float(p.get('positionAmt', 0)) != 0:
                        logger.info(f"Skipping {symbol}: position already open")
                        return {'status': 'skipped', 'message': 'position already open'}
        except Exception:
            pass

        # --- Determine symbol exchange constraints ---
        sym_info = _get_symbol_info(symbol) or {}
        tick = None
        step = None
        min_notional = None
        try:
            for f in sym_info.get('filters', []):
                if f.get('filterType') == 'PRICE_FILTER':
                    tick = f.get('tickSize')
                if f.get('filterType') == 'LOT_SIZE':
                    step = f.get('stepSize')
                if f.get('filterType') == 'MIN_NOTIONAL':
                    min_notional = f.get('minNotional') or f.get('notional')
        except Exception:
            pass

        # --- Compute leverage: use maximum allowed <= configured TRADE_CONFIG leverage ---
        desired_lev = int(TRADE_CONFIG.get('leverage', LEVERAGE))
        max_allowed = desired_lev
        try:
            lb = make_binance_request('GET', '/fapi/v1/leverageBracket', {})
            if lb.get('status') == 'ok':
                for item in lb.get('data', []):
                    if item.get('symbol') == symbol:
                        br = item.get('brackets') or []
                        if br:
                            max_allowed = max(int(b.get('initialLeverage', desired_lev)) for b in br)
                        break
        except Exception:
            pass

        leverage_to_apply = min(desired_lev, max_allowed)

        # --- Compute notional and quantity using minNotional (lowest margin) ---
        # prefer using exchange min_notional if available
        use_notional = None
        try:
            if min_notional:
                use_notional = float(min_notional)
        except Exception:
            use_notional = None

        # fallback to TRADE_SIZE * leverage if min_notional not present
        if not use_notional:
            try:
                from trading_config import TRADE_SIZE as _ts
            except Exception:
                _ts = float(os.getenv('TRADE_SIZE', 0.20))
            use_notional = float(_ts) * float(leverage_to_apply)

        # fetch current price if entry_price not provided
        if entry_price <= 0:
            try:
                client = binance_client.get_client()
                ticker = client.futures_symbol_ticker(symbol=symbol)
                entry_price = float(ticker.get('price') or ticker.get('lastPrice') or entry_price)
            except Exception:
                pass

        qty = use_notional / (entry_price if entry_price > 0 else 1.0)

        # quantize qty to step
        try:
            if step:
                s = float(step)
                import math
                decimals = max(0, int(round(-math.log10(s)))) if s < 1 else 0
                qty = math.floor(qty / s) * s
                qty = round(qty, decimals)
        except Exception:
            pass

        # minimal safety: ensure qty > 0
        if qty <= 0:
            return {'status': 'error', 'message': 'quantity computed <= 0'}

        # --- Apply leverage/margin and place order ---
        try:
            set_leverage(symbol, int(leverage_to_apply))
        except Exception as e:
            logger.debug(f"set_leverage failed for {symbol}: {e}")
        try:
            set_margin_type(symbol, TRADE_CONFIG.get('margin_type', 'CROSSED'))
        except Exception:
            pass

        result = place_order_with_stops(
            symbol=symbol,
            side=action,
            quantity=qty,
            entry_price=entry_price,
            tp_percent=TRADE_CONFIG['take_profit_percent'],
            sl_percent=TRADE_CONFIG['stop_loss_percent']
        )
        
        # Log trade
        log_trade(signal_data, result)
        
        return result
    
    except Exception as e:
        logger.error(f"Error processing signal: {e}")
        return {'status': 'error', 'message': str(e)}

def log_trade(signal, result):
    """Log executed trades"""
    log_entry = {
        'timestamp': datetime.now().isoformat(),
        'environment': 'TESTNET' if USE_TESTNET else 'MAINNET',
        'signal': signal,
        'result': result
    }
    
    try:
        with open('data/binance_real_trades.jsonl', 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
    except Exception as e:
        logger.warning(f"Could not log trade: {e}")

print("""
=======================================================================
BINANCE REAL TRADING MODULE - CREDENCIALES CARGADAS
=======================================================================
Las credenciales se cargan desde .env

Para cambiar entre TESTNET y MAINNET, edita .env:
BINANCE_MODE=testnet (seguro) o BINANCE_MODE=mainnet (dinero real)
=======================================================================
""")
