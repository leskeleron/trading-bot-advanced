from binance.client import Client
from dotenv import load_dotenv
import os

load_dotenv()

def get_client():
    api_key = os.environ.get('BINANCE_API_KEY')
    api_secret = os.environ.get('BINANCE_API_SECRET')
    return Client(api_key, api_secret)

def get_futures_trades(client):
    try:
        return client.futures_account_trades()
    except Exception as e:
        print("Error getting futures trades:", e)
        return []

def get_futures_positions(client):
    try:
        return client.futures_position_information()
    except Exception as e:
        print("Error getting futures positions:", e)
        return []


def get_futures_exchange_info(client):
    """Return futures exchange info (symbols metadata)."""
    try:
        return client.futures_exchange_info()
    except Exception as e:
        print("Error getting futures exchange info:", e)
        return {}


def get_tradable_symbols(client, quote_asset='USDT', contract_type='PERPETUAL'):
    """Return a filtered list of tradable futures symbols.

    Filters by symbol status 'TRADING', quote asset (default USDT) and contractType when available.
    """
    info = get_futures_exchange_info(client)
    out = []
    try:
        symbols = info.get('symbols') or []
        for s in symbols:
            status = s.get('status')
            quote = s.get('quoteAsset') or s.get('quoteAssetSymbol') or ''
            ctype = s.get('contractType')
            if status == 'TRADING' and quote.upper() == quote_asset.upper():
                if not contract_type or (ctype and contract_type.upper() in str(ctype).upper()) or ctype is None:
                    out.append(s.get('symbol'))
    except Exception as e:
        print('get_tradable_symbols error:', e)
    return out


def get_24h_tickers(client):
    """Return a list of 24h tickers from futures ticker endpoint.

    Returns list of dicts with at least 'symbol' and 'quoteVolume' or 'volume'.
    """
    try:
        res = client.futures_ticker()
        # futures_ticker may return a dict for single symbol or list for all
        if isinstance(res, dict):
            return [res]
        return res or []
    except Exception as e:
        print('get_24h_tickers error:', e)
        return []