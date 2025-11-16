#!/usr/bin/env python3
"""
Analyze mega-scan results from data/sim_scan_results.jsonl
Produces a summary report with top/worst performers by PnL, winrate, and trades.
"""
import sys
import os
from collections import defaultdict

sys.path.insert(0, os.getcwd())
import scan_engine

def analyze_results():
    print("=" * 100)
    print("ANÁLISIS DE RESULTADOS DEL MEGA-SCAN")
    print("=" * 100)
    print()
    
    # Fetch all results
    results = scan_engine.fetch_results(last_n=10000)  # fetch all
    
    if not results:
        print("❌ No hay resultados disponibles")
        return
    
    print(f"📊 Total de resultados: {len(results)}")
    
    # Parse results
    successful = []
    errors = []
    
    for r in results:
        sym = r.get('symbol', '?')
        tf = r.get('timeframe', '?')
        
        if r.get('error'):
            errors.append({'symbol': sym, 'timeframe': tf, 'error': r['error']})
        else:
            result = r.get('result', {})
            total_pnl = result.get('total_pnl')
            if total_pnl is None and result.get('final_balance'):
                try:
                    total_pnl = float(result.get('final_balance')) - 1000.0
                except Exception:
                    total_pnl = None
            
            trades = result.get('trades', [])
            wins = sum(1 for t in trades if (t.get('pnl') or t.get('raw_pnl') or 0) > 0)
            total_trades = len(trades)
            winrate = (wins / total_trades * 100.0) if total_trades > 0 else 0.0
            
            successful.append({
                'symbol': sym,
                'timeframe': tf,
                'total_pnl': total_pnl if total_pnl is not None else 0.0,
                'trades': total_trades,
                'wins': wins,
                'winrate': winrate
            })
    
    print(f"✅ Exitosos: {len(successful)}")
    print(f"❌ Errores: {len(errors)}")
    print()
    
    if errors:
        print("Primeros 10 errores:")
        print("-" * 100)
        for e in errors[:10]:
            print(f"  {e['symbol']:10s} {e['timeframe']:4s} - {e['error']}")
        print()
    
    if successful:
        # Sort by total_pnl
        successful.sort(key=lambda x: x['total_pnl'], reverse=True)
        
        print("TOP 20 PARES (por PnL total):")
        print("-" * 100)
        print(f"{'#':3s} {'Pair':12s} {'TF':6s} {'PnL':>12s} {'Trades':>8s} {'Wins':>8s} {'Winrate':>10s}")
        print("-" * 100)
        for i, r in enumerate(successful[:20], 1):
            print(f"{i:3d} {r['symbol']:12s} {r['timeframe']:6s} {r['total_pnl']:>12.2f} {r['trades']:>8d} {r['wins']:>8d} {r['winrate']:>9.1f}%")
        
        print()
        print()
        
        # Bottom 10 (worst)
        print("BOTTOM 10 PARES (por PnL total):")
        print("-" * 100)
        print(f"{'#':3s} {'Pair':12s} {'TF':6s} {'PnL':>12s} {'Trades':>8s} {'Wins':>8s} {'Winrate':>10s}")
        print("-" * 100)
        for i, r in enumerate(successful[-10:][::-1], 1):
            print(f"{i:3d} {r['symbol']:12s} {r['timeframe']:6s} {r['total_pnl']:>12.2f} {r['trades']:>8d} {r['wins']:>8d} {r['winrate']:>9.1f}%")
        
        print()
        print()
        
        # Sort by winrate
        successful_with_trades = [r for r in successful if r['trades'] > 0]
        successful_with_trades.sort(key=lambda x: x['winrate'], reverse=True)
        
        print("TOP 15 PARES (por Winrate):")
        print("-" * 100)
        print(f"{'#':3s} {'Pair':12s} {'TF':6s} {'Winrate':>10s} {'PnL':>12s} {'Trades':>8s}")
        print("-" * 100)
        for i, r in enumerate(successful_with_trades[:15], 1):
            print(f"{i:3d} {r['symbol']:12s} {r['timeframe']:6s} {r['winrate']:>9.1f}% {r['total_pnl']:>12.2f} {r['trades']:>8d}")
        
        print()
        print()
        
        # Aggregate by symbol (all TFs)
        by_symbol = defaultdict(lambda: {'pnls': [], 'trades': [], 'wins': []})
        for r in successful:
            sym = r['symbol']
            by_symbol[sym]['pnls'].append(r['total_pnl'])
            by_symbol[sym]['trades'].append(r['trades'])
            by_symbol[sym]['wins'].append(r['wins'])
        
        agg = []
        for sym, data in by_symbol.items():
            agg.append({
                'symbol': sym,
                'avg_pnl': sum(data['pnls']) / len(data['pnls']),
                'total_pnl': sum(data['pnls']),
                'total_trades': sum(data['trades']),
                'timeframes': len(data['pnls'])
            })
        
        agg.sort(key=lambda x: x['total_pnl'], reverse=True)
        
        print("TOP 20 PARES (agregado por símbolo, todas las TFs):")
        print("-" * 100)
        print(f"{'#':3s} {'Pair':12s} {'Total PnL':>12s} {'Avg PnL':>12s} {'Trades':>8s} {'TFs':>4s}")
        print("-" * 100)
        for i, r in enumerate(agg[:20], 1):
            print(f"{i:3d} {r['symbol']:12s} {r['total_pnl']:>12.2f} {r['avg_pnl']:>12.2f} {r['total_trades']:>8d} {r['timeframes']:>4d}")
        
        print()
        print()
        
        # Summary statistics
        total_trades_all = sum(r['trades'] for r in successful)
        total_wins = sum(r['wins'] for r in successful)
        overall_winrate = (total_wins / total_trades_all * 100.0) if total_trades_all > 0 else 0.0
        total_pnl_all = sum(r['total_pnl'] for r in successful)
        avg_pnl = total_pnl_all / len(successful) if successful else 0.0
        
        print("ESTADÍSTICAS GLOBALES:")
        print("-" * 100)
        print(f"Total PnL (todos los pares/TFs): {total_pnl_all:>12.2f}")
        print(f"PnL promedio por par/TF:         {avg_pnl:>12.2f}")
        print(f"Trades totales:                  {total_trades_all:>12d}")
        print(f"Wins totales:                    {total_wins:>12d}")
        print(f"Winrate global:                  {overall_winrate:>11.1f}%")
        print()
    
    print("=" * 100)

if __name__ == '__main__':
    analyze_results()
