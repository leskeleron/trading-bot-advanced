from rich.table import Table
from rich.console import Console
from rich.panel import Panel

def show_dashboard(pnl_per_pair, total_pnl):
    console = Console()
    table = Table(title="Monitoreo PnL Futuros Binance")
    table.add_column("Par", justify="left")
    table.add_column("PnL Total", justify="right")
    for symbol, pnl in pnl_per_pair.items():
        color = "green" if pnl >= 0 else "red"
        table.add_row(symbol, f"[{color}]{pnl:.2f}[/{color}]")
    pnl_color = "green" if total_pnl >= 0 else "red"
    console.clear()
    console.print(Panel(f"PNL TOTAL: [{pnl_color}]{total_pnl:.2f}[/{pnl_color}]", expand=False, style=pnl_color))
    console.print(table)