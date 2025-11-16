import os
import argparse
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import plotly.io as pio

ROOT = os.path.dirname(os.path.dirname(__file__))
CSV_IN = os.path.join(ROOT, 'data', 'pnl_snapshots_expanded.csv')
OUT_HTML = os.path.join(ROOT, 'data', 'pnl_plot.html')


def build_plots(df, out_html, top_n=None, save_png=None):
    # Ensure timestamp is datetime
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values('timestamp')

    # Total PnL plot
    fig_total = px.line(df, x='timestamp', y='total_pnl', title='Total PnL over time')

    # Per-pair lines
    pair_cols = [c for c in df.columns if c not in ('timestamp', 'total_pnl', 'trades_count', 'positions_count')]

    # If top_n provided, pick top N by absolute sum of pnl
    if top_n is not None and top_n > 0:
        sums = df[pair_cols].abs().sum().sort_values(ascending=False)
        top = list(sums.head(top_n).index)
        pair_cols = top

    fig_pairs = go.Figure()
    for col in pair_cols:
        if df[col].abs().sum() == 0:
            continue
        fig_pairs.add_trace(go.Scatter(x=df['timestamp'], y=df[col], mode='lines+markers', name=col))
    fig_pairs.update_layout(title='PnL per pair over time', xaxis_title='timestamp', yaxis_title='PnL')

    # Combine into single HTML with two divs
    with open(out_html, 'w', encoding='utf-8') as f:
        f.write('<html><head><meta charset="utf-8" /></head><body>')
        f.write('<h1>PNL Dashboard (export)</h1>')
        f.write(fig_total.to_html(full_html=False, include_plotlyjs='cdn'))
        f.write('<hr/>')
        f.write(fig_pairs.to_html(full_html=False, include_plotlyjs=False))
        f.write('</body></html>')

    # Optionally save PNG
    if save_png:
        # Save total and pairs separately
        png_total = save_png if save_png.endswith('.png') else save_png + '_total.png'
        png_pairs = save_png if save_png.endswith('.png') else save_png + '_pairs.png'
        try:
            pio.write_image(fig_total, png_total, format='png')
            pio.write_image(fig_pairs, png_pairs, format='png')
        except Exception as e:
            print('Warning: failed to write PNGs using kaleido:', e)


def main():
    parser = argparse.ArgumentParser(description='Generate PnL plots (HTML and optional PNG)')
    parser.add_argument('--csv', default=CSV_IN, help='Input expanded CSV')
    parser.add_argument('--out', default=OUT_HTML, help='Output HTML file')
    parser.add_argument('--top', type=int, default=0, help='Show top N pairs only (0 = all)')
    parser.add_argument('--png', default=None, help='Base path to save PNGs (optional)')
    args = parser.parse_args()

    if not os.path.exists(args.csv):
        print('Expanded CSV not found. Run scripts/export_csv_expanded.py first.')
        return
    df = pd.read_csv(args.csv)
    top_n = args.top if args.top > 0 else None
    build_plots(df, args.out, top_n=top_n, save_png=args.png)
    print('Wrote interactive plot to', args.out)


if __name__ == '__main__':
    main()
