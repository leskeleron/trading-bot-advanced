def calculate_all_pnl(trades, positions):
    pnl_data = {}
    total_pnl = 0
    # Realized PnL por trade
    for trade in trades:
        symbol = trade['symbol']
        pnl = float(trade.get('realizedPnl', 0))
        pnl_data[symbol] = pnl_data.get(symbol, 0) + pnl
        total_pnl += pnl

    # Unrealized PnL por posición
    for pos in positions:
        symbol = pos['symbol']
        upnl = float(pos.get('unrealizedProfit', 0))
        pnl_data[symbol] = pnl_data.get(symbol, 0) + upnl
        total_pnl += upnl

    return pnl_data, total_pnl