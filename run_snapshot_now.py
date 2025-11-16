#!/usr/bin/env python
"""Script pequeño para forzar un snapshot inmediato y guardarlo en data/pnl_snapshots.jsonl
Usa las funciones existentes: binance_client, pnl_calculator, data_logger
"""
import os
import binance_client
import pnl_calculator
import data_logger

if __name__ == '__main__':
    client = binance_client.get_client()
    trades = binance_client.get_futures_trades(client)
    positions = binance_client.get_futures_positions(client)
    pnl_per_pair, total_pnl = pnl_calculator.calculate_all_pnl(trades, positions)
    snap = data_logger.save_snapshot(trades, positions, pnl_per_pair, total_pnl)
    print('Snapshot guardado:', snap.get('timestamp'))
