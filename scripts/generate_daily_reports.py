import os
import datetime
import subprocess

ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(ROOT, 'data')
REPORTS_DIR = os.path.join(DATA_DIR, 'reports')


def ensure_dirs():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def run_command(cmd):
    print('>',' '.join(cmd))
    res = subprocess.run(cmd, cwd=ROOT)
    return res.returncode


def main():
    ensure_dirs()
    today = datetime.date.today().isoformat()
    outdir = os.path.join(REPORTS_DIR, today)
    os.makedirs(outdir, exist_ok=True)

    # 1) Export expanded CSV
    ret = run_command(['python', 'scripts/export_csv_expanded.py'])
    if ret != 0:
        print('export_csv_expanded failed')
        return

    # 2) Generate interactive HTML and PNGs for top 10 pairs
    html_out = os.path.join('data', 'pnl_plot.html')
    png_base = os.path.join(outdir, 'pnl')
    ret = run_command(['python', 'scripts/plot_pnl.py', '--top', '10', '--out', html_out, '--png', png_base])
    if ret != 0:
        print('plot_pnl failed')
        return

    # 3) Copy produced files into report folder (html + pngs + expanded csv)
    import shutil
    shutil.copy(os.path.join(DATA_DIR, 'pnl_snapshots_expanded.csv'), os.path.join(outdir, 'pnl_snapshots_expanded.csv'))
    shutil.copy(os.path.join(DATA_DIR, 'pnl_plot.html'), os.path.join(outdir, 'pnl_plot.html'))
    # copy PNGs
    for fname in [png_base + '_total.png', png_base + '_pairs.png']:
        if os.path.exists(fname):
            dest = os.path.join(outdir, os.path.basename(fname))
            try:
                if os.path.abspath(fname) != os.path.abspath(dest):
                    shutil.copy(fname, dest)
                else:
                    # same file, skip
                    pass
            except shutil.SameFileError:
                pass

    print('Reports generated in', outdir)


if __name__ == '__main__':
    main()
