import os
import json
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
SNAPSHOT_FILE = os.path.join(DATA_DIR, "pnl_snapshots.jsonl")


def _ensure_dirs():
    os.makedirs(RAW_DIR, exist_ok=True)


def save_snapshot(trades, positions, pnl_per_pair, total_pnl):
    """Guarda un snapshot del estado actual.

    - Apendea una línea JSON en `data/pnl_snapshots.jsonl` con: timestamp, total_pnl, pnl_per_pair, trades_count, positions_count
    - Guarda trades y positions completos en `data/raw/<timestamp>_trades.json` y `..._positions.json` para análisis posterior
    """
    _ensure_dirs()
    ts = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

    snapshot = {
        "timestamp": ts,
        "total_pnl": float(total_pnl),
        "pnl_per_pair": {k: float(v) for k, v in (pnl_per_pair or {}).items()},
        "trades_count": len(trades) if trades is not None else 0,
        "positions_count": len(positions) if positions is not None else 0
    }

    # Append snapshot line
    with open(SNAPSHOT_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(snapshot, ensure_ascii=False) + "\n")

    # Save raw data for this timestamp
    safe_ts = ts.replace(':', '-')
    trades_file = os.path.join(RAW_DIR, f"{safe_ts}_trades.json")
    positions_file = os.path.join(RAW_DIR, f"{safe_ts}_positions.json")

    try:
        with open(trades_file, "w", encoding="utf-8") as f:
            json.dump(trades or [], f, ensure_ascii=False, indent=2)
        with open(positions_file, "w", encoding="utf-8") as f:
            json.dump(positions or [], f, ensure_ascii=False, indent=2)
    except Exception:
        # No queremos que fallos en el guardado de raw interrumpan el loop principal
        pass

    return snapshot
