"""
TradingView Webhook Handler for 3Commas Integration
Receives signals from TradingView and forwards to 3Commas for real trading
"""

import json
import requests
import time
from datetime import datetime
import logging
import hmac
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import 3Commas configuration
try:
    from three_commas_config import (
        THREE_COMMAS_API_KEY,
        THREE_COMMAS_API_SECRET,
        SIGNAL_SECRET,
        RISK_CONFIG
    )
except ImportError:
    logger.error("⚠️  three_commas_config.py not found or not configured!")
    THREE_COMMAS_API_KEY = None
    THREE_COMMAS_API_SECRET = None
    SIGNAL_SECRET = None
    RISK_CONFIG = {}

THREE_COMMAS_BASE_URL = "https://api.3commas.io"

def generate_3commas_signature(request_body, secret):
    """Generate HMAC signature for 3Commas API requests"""
    return hmac.new(
        secret.encode(),
        request_body.encode(),
        hashlib.sha256
    ).hexdigest()

def make_3commas_request(method, endpoint, payload=None):
    """Make authenticated request to 3Commas API"""
    if not THREE_COMMAS_API_KEY or not THREE_COMMAS_API_SECRET:
        return {'status': 'error', 'message': '3Commas credentials not configured'}
    
    url = f"{THREE_COMMAS_BASE_URL}{endpoint}"
    nonce = str(int(time.time() * 1000))
    
    # Prepare request body
    if payload:
        request_body = json.dumps(payload)
    else:
        request_body = ""
    
    # Generate signature
    signature = generate_3commas_signature(request_body, THREE_COMMAS_API_SECRET)
    
    # Headers with authentication
    headers = {
        'Content-Type': 'application/json',
        'APIKEY': THREE_COMMAS_API_KEY,
        'Signature': signature,
        'Nonce': nonce
    }
    
    try:
        if method.upper() == 'GET':
            response = requests.get(url, headers=headers, timeout=10)
        elif method.upper() == 'POST':
            response = requests.post(url, json=payload, headers=headers, timeout=10)
        elif method.upper() == 'PUT':
            response = requests.put(url, json=payload, headers=headers, timeout=10)
        else:
            return {'status': 'error', 'message': 'Invalid HTTP method'}
        
        if response.status_code in [200, 201]:
            return {'status': 'ok', 'data': response.json()}
        else:
            logger.error(f"3Commas API error {response.status_code}: {response.text}")
            return {'status': 'error', 'message': f'API error: {response.status_code}', 'details': response.text}
    
    except Exception as e:
        logger.error(f"Request error: {e}")
        return {'status': 'error', 'message': str(e)}

def get_account_id():
    """Get primary account ID from 3Commas"""
    result = make_3commas_request('GET', '/api/v2/accounts')
    if result['status'] == 'ok' and result['data']:
        accounts = result['data']
        # Find Binance account (futures)
        for account in accounts:
            if account.get('exchange') == 'binance' and account.get('account_type') == 'futures':
                return account.get('id')
    return None

def create_deal_on_3commas(symbol, action, entry_price, quantity):
    """
    Create a new deal on 3Commas
    symbol: e.g., "BTC/USDT"
    action: "buy" or "sell"
    entry_price: entry price for the deal
    quantity: amount of contracts/coins
    """
    account_id = get_account_id()
    if not account_id:
        return {'status': 'error', 'message': 'Could not get account ID from 3Commas'}
    
    # Prepare deal payload
    payload = {
        'account_id': account_id,
        'pair': symbol,
        'side': 'long' if action.lower() == 'buy' else 'short',
        'leverage': RISK_CONFIG.get('leverage', 20),
        'quantity': quantity,
        'entry_price': entry_price,
        'take_profit_percent': RISK_CONFIG.get('take_profit_percent', 10),
        'stop_loss_percent': RISK_CONFIG.get('stop_loss_percent', 5),
        'position_type': 'futures'
    }
    
    logger.info(f"Creating deal: {action.upper()} {quantity} {symbol} @ ${entry_price}")
    
    result = make_3commas_request('POST', '/api/v2/deals', payload)
    
    if result['status'] == 'ok':
        logger.info(f"✅ Deal created on 3Commas: {result['data']}")
        return result
    else:
        logger.error(f"Failed to create deal: {result}")
        return result

def parse_tradingview_signal(webhook_data):
    """Parse TradingView webhook payload"""
    try:
        signal = {
            'timestamp': webhook_data.get('timestamp'),
            'symbol': webhook_data.get('tv_instrument'),
            'exchange': webhook_data.get('tv_exchange'),
            'action': webhook_data.get('action'),
            'trigger_price': float(webhook_data.get('trigger_price', 0)),
            'amount': float(webhook_data.get('order', {}).get('amount', 0)),
            'market_position': webhook_data.get('strategy_info', {}).get('market_position'),
            'market_position_size': webhook_data.get('strategy_info', {}).get('market_position_size'),
        }
        return signal
    except Exception as e:
        logger.error(f"Error parsing TradingView signal: {e}")
        return None

def process_webhook(webhook_payload):
    """
    Main webhook processor for TradingView signals
    Converts to 3Commas format and executes real trades
    """
    logger.info("📨 TradingView Webhook received")
    
    # Verify signal comes from TradingView (optional)
    if not webhook_payload:
        return {'status': 'error', 'message': 'Empty payload'}
    
    # Parse signal
    signal = parse_tradingview_signal(webhook_payload)
    if not signal:
        return {'status': 'error', 'message': 'Failed to parse signal'}
    
    logger.info(f"Signal: {signal['action'].upper()} {signal['symbol']} @ ${signal['trigger_price']}")
    
    # Convert symbol format (BTCUSDT -> BTC/USDT)
    symbol = signal['symbol']
    if 'USDT' in symbol:
        symbol_3commas = symbol.replace('USDT', '/USDT')
    elif 'BUSD' in symbol:
        symbol_3commas = symbol.replace('BUSD', '/BUSD')
    else:
        symbol_3commas = symbol
    
    # Create deal on 3Commas
    result = create_deal_on_3commas(
        symbol=symbol_3commas,
        action=signal['action'],
        entry_price=signal['trigger_price'],
        quantity=signal['amount']
    )
    
    # Log transaction
    log_entry = {
        'timestamp': datetime.now().isoformat(),
        'signal': signal,
        'result': result
    }
    
    try:
        with open('data/tradingview_log.jsonl', 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
    except Exception as e:
        logger.warning(f"Could not write log: {e}")
    
    return result
