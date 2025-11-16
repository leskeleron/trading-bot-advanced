import os
import json
from datetime import datetime
import binance_client

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
STATE_FILE = os.path.join(DATA_DIR, 'sim_state.json')

DEFAULT_STATE = {
    'created_at': datetime.utcnow().isoformat() + 'Z',
    'equity': 1000.0,
    'initial_equity': 1000.0,
    'position_size_pct': 0.1,
    'leverage': 3,
    'fee_rate': 0.0004,  # 0.04% per side
    'positions': {},  # symbol -> position dict
    'trades': []
}


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def load_state():
    _ensure_data_dir()
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    # write default
    save_state(DEFAULT_STATE.copy())
    return DEFAULT_STATE.copy()


def save_state(state):
    _ensure_data_dir()
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def reset_state(equity=None):
    state = DEFAULT_STATE.copy()
    if equity is not None:
        state['equity'] = float(equity)
        state['initial_equity'] = float(equity)
    save_state(state)
    return state


def _now_ts():
    return datetime.utcnow().isoformat() + 'Z'


def apply_alert(payload):
    """Apply a TradingView alert payload to the simulator.
    Expected payload keys: symbol, action (buy/sell/close), price (optional), size (optional), timeframe (optional)
    Returns the saved trade/event or None.
    """
    state = load_state()
    symbol = None
    action = None
    price = None
    timeframe = None

    # payload may be nested under 'payload' key if coming from stored alerts
    if isinstance(payload, dict) and 'payload' in payload and isinstance(payload['payload'], dict):
        payload = payload['payload']

    if not isinstance(payload, dict):
        return {'error': 'invalid payload'}

    symbol = payload.get('symbol') or payload.get('ticker') or payload.get('s')
    action = (payload.get('action') or payload.get('side') or '').lower()
    timeframe = payload.get('timeframe') or payload.get('tf')

    # If TradingView includes price in message use it; otherwise payload may have 'price'
    try:
        price = float(payload.get('price')) if payload.get('price') is not None else None
    except Exception:
        price = None

    # fallback: if payload contains 'close' or 'c'
    try:
        if price is None and payload.get('close') is not None:
            price = float(payload.get('close'))
    except Exception:
        pass

    # Validate
    if not symbol or not action:
        return {'error': 'symbol/action required', 'payload': payload}

    symbol = symbol.upper()
    action = action.lower()
    st = state
    equity = float(st.get('equity', 1000.0))
    # allow payload override for leverage/position_size_pct
    pos_size_pct = float(payload.get('position_size_pct', st.get('position_size_pct', 0.1)))
    leverage = float(payload.get('leverage', st.get('leverage', 3)))
    fee_rate = float(st.get('fee_rate', 0.0004))

    # If price missing, try to fetch market price from Binance (requires API keys)
    if price is None:
        try:
            client = binance_client.get_client()
            # try futures mark price
            try:
                mp = client.futures_mark_price(symbol=symbol)
                # mp may be a dict or list
                if isinstance(mp, dict):
                    price_str = mp.get('markPrice') or mp.get('price') or mp.get('lastPrice')
                elif isinstance(mp, list) and len(mp) > 0 and isinstance(mp[0], dict):
                    price_str = mp[0].get('markPrice') or mp[0].get('price') or mp[0].get('lastPrice')
                else:
                    price_str = None
                if price_str is not None:
                    price = float(price_str)
            except Exception:
                # fallback to ticker price
                try:
                    t = client.futures_symbol_ticker(symbol=symbol)
                    if isinstance(t, dict):
                        price = float(t.get('price') or t.get('lastPrice') or 0)
                except Exception:
                    price = None
        except Exception:
            price = None

    # If still missing price, record event and return (cannot compute sizes)
    if price is None:
        event = {
            'ts': _now_ts(),
            'symbol': symbol,
            'action': action,
            'price': None,
            'note': 'no_price_in_payload'
        }
        st.setdefault('trades', []).append(event)
        save_state(st)
        return {'stored': True, 'event': event}

    # get current position for symbol (support multiple timeframes)
    def _pos_key(sym, tf):
        return sym if not tf else f"{sym}__{tf}"

    positions = st.setdefault('positions', {})
    pos_key = _pos_key(symbol, timeframe)
    current = positions.get(pos_key)

    # define helper to compute notional and size
    notional = equity * pos_size_pct * leverage
    size = notional / price if price > 0 else 0

    # normalize actions
    if action in ('buy', 'long', 'enter_long'):
        side = 'long'
    elif action in ('sell', 'short', 'enter_short'):
        side = 'short'
    elif action in ('close', 'flat', 'exit'):
        side = 'close'
    else:
        side = action

    trade_record = None

    if side == 'close':
        if current:
            # close existing
            entry_price = current.get('entry_price')
            entry_size = current.get('size')
            entry_side = current.get('side')
            if entry_side == 'long':
                pnl = (price - entry_price) * entry_size
            else:
                pnl = (entry_price - price) * entry_size
            # fees both sides
            fee = abs(price * entry_size) * fee_rate * 2
            pnl_after_fees = pnl - fee
            st['equity'] = equity + pnl_after_fees
            trade_record = {
                'ts': _now_ts(),
                'symbol': symbol,
                'timeframe': current.get('timeframe'),
                'side': entry_side,
                'entry_price': entry_price,
                'exit_price': price,
                'size': entry_size,
                'pnl': pnl_after_fees,
                'raw_pnl': pnl,
                'fee': fee,
                'note': 'closed_via_alert'
            }
            st.setdefault('trades', []).append(trade_record)
            # remove position
            positions.pop(pos_key, None)
        else:
            # nothing to close
            trade_record = {'ts': _now_ts(), 'symbol': symbol, 'action': 'close', 'note': 'no_position'}
            st.setdefault('trades', []).append(trade_record)
    elif side in ('long', 'short'):
        if current:
            # if same side, ignore
            if current.get('side') == side:
                trade_record = {'ts': _now_ts(), 'symbol': symbol, 'action': 'noop', 'note': 'already_in_position', 'side': side}
                st.setdefault('trades', []).append(trade_record)
            else:
                # close opposite then open new
                entry_price = current.get('entry_price')
                entry_size = current.get('size')
                entry_side = current.get('side')
                if entry_side == 'long':
                    pnl = (price - entry_price) * entry_size
                else:
                    pnl = (entry_price - price) * entry_size
                fee = abs(price * entry_size) * fee_rate * 2
                pnl_after_fees = pnl - fee
                st['equity'] = equity + pnl_after_fees
                close_rec = {
                    'ts': _now_ts(),
                    'symbol': symbol,
                    'timeframe': current.get('timeframe'),
                    'side': entry_side,
                    'entry_price': entry_price,
                    'exit_price': price,
                    'size': entry_size,
                    'pnl': pnl_after_fees,
                    'raw_pnl': pnl,
                    'fee': fee,
                    'note': 'closed_opposite_alert'
                }
                st.setdefault('trades', []).append(close_rec)
                # now open new
                equity = float(st.get('equity', equity))
                notional = equity * pos_size_pct * leverage
                size = notional / price if price > 0 else 0
                positions[pos_key] = {'side': side, 'entry_price': price, 'size': size, 'opened_at': _now_ts(), 'timeframe': timeframe}
                fee_open = abs(price * size) * fee_rate
                st['equity'] = float(st.get('equity', equity)) - fee_open
                open_rec = {'ts': _now_ts(), 'symbol': symbol, 'side': side, 'entry_price': price, 'size': size, 'fee': fee_open, 'note': 'opened_after_close'}
                st.setdefault('trades', []).append(open_rec)
                trade_record = {'closed': close_rec, 'opened': open_rec}
        else:
            # open new
            positions[pos_key] = {'side': side, 'entry_price': price, 'size': size, 'opened_at': _now_ts(), 'timeframe': timeframe}
            fee_open = abs(price * size) * fee_rate
            st['equity'] = float(st.get('equity', equity)) - fee_open
            open_rec = {'ts': _now_ts(), 'symbol': symbol, 'side': side, 'entry_price': price, 'size': size, 'fee': fee_open, 'note': 'opened_via_alert'}
            st.setdefault('trades', []).append(open_rec)
            trade_record = open_rec
    else:
        trade_record = {'ts': _now_ts(), 'symbol': symbol, 'action': action, 'note': 'unknown_action'}
        st.setdefault('trades', []).append(trade_record)

    save_state(st)
    return {'stored': True, 'event': trade_record, 'equity': st.get('equity'), 'positions': st.get('positions')}


def get_state():
    return load_state()


def get_pnl_summary_by_symbol_timeframe(use_price_lookup=True):
    """Aggregate realized + unrealized PnL grouped by symbol__timeframe.
    Returns a dict keyed by 'SYMBOL__TF' (or SYMBOL if tf is None) with keys:
      { 'symbol', 'timeframe', 'realized', 'unrealized', 'trades' }
    """
    st = load_state()
    trades = st.get('trades', [])
    positions = st.get('positions', {})
    summary = {}

    # aggregate realized from historical trades
    for t in trades:
        sym = t.get('symbol')
        tf = t.get('timeframe') or t.get('timeframe')
        if not sym:
            continue
        key = sym if not tf else f"{sym}__{tf}"
        rec = summary.setdefault(key, {'symbol': sym, 'timeframe': tf, 'realized': 0.0, 'unrealized': 0.0, 'trades': 0})
        # prefer raw_pnl when available (pre-fee PnL), else use pnl
        try:
            if 'raw_pnl' in t and t.get('raw_pnl') is not None:
                rec['realized'] += float(t.get('raw_pnl', 0.0))
            elif 'pnl' in t and t.get('pnl') is not None:
                rec['realized'] += float(t.get('pnl', 0.0))
        except Exception:
            pass
        rec['trades'] = rec.get('trades', 0) + 1

    # compute unrealized for open positions using current market prices when possible
    client = None
    if use_price_lookup:
        try:
            client = binance_client.get_client()
        except Exception:
            client = None

    for pos_key, pos in positions.items():
        # pos_key expected like SYMBOL or SYMBOL__TF
        if '__' in pos_key:
            sym, tf = pos_key.split('__', 1)
        else:
            sym, tf = pos_key, pos.get('timeframe')
        key = pos_key
        rec = summary.setdefault(key, {'symbol': sym, 'timeframe': tf, 'realized': 0.0, 'unrealized': 0.0, 'trades': 0})
        try:
            curr_price = None
            # If caller doesn't want live lookups, skip external calls and assume unrealized=0
            if client:
                try:
                    mp = client.futures_mark_price(symbol=sym)
                    if isinstance(mp, dict):
                        price_str = mp.get('markPrice') or mp.get('price') or mp.get('lastPrice')
                    elif isinstance(mp, list) and len(mp) > 0 and isinstance(mp[0], dict):
                        price_str = mp[0].get('markPrice') or mp[0].get('price')
                    else:
                        price_str = None
                    if price_str is not None:
                        curr_price = float(price_str)
                except Exception:
                    try:
                        tck = client.futures_symbol_ticker(symbol=sym)
                        if isinstance(tck, dict):
                            curr_price = float(tck.get('price') or tck.get('lastPrice') or 0)
                    except Exception:
                        curr_price = None

            if curr_price is not None:
                entry_price = float(pos.get('entry_price', 0.0))
                size = float(pos.get('size', 0.0))
                side = pos.get('side', 'long')
                if side == 'long':
                    u = (curr_price - entry_price) * size
                else:
                    u = (entry_price - curr_price) * size
                rec['unrealized'] += float(u)
            else:
                # no live price: set unrealized = 0 (fast response)
                rec['unrealized'] += 0.0
        except Exception:
            # ignore errors during price fetch / calc
            pass

    return summary
