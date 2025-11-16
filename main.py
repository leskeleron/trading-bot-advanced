import os
import binance_client
import pnl_calculator
import display
import data_logger
import time


def main():
    """Run dashboard in real-time but save snapshots only at configured interval.

    Behavior:
    - Dashboard updates every DISPLAY_INTERVAL seconds (default 10).
    - Snapshots are saved only when SNAPSHOT_INTERVAL seconds have passed since last snapshot (default 3600 = 1 hour).
    - SNAPSHOT_INTERVAL can be overridden with the environment variable `SNAPSHOT_INTERVAL` (seconds).
    """
    client = binance_client.get_client()

    # intervals
    try:
        snapshot_interval = int(os.environ.get('SNAPSHOT_INTERVAL', '3600'))
    except Exception:
        snapshot_interval = 3600
    try:
        display_interval = int(os.environ.get('DISPLAY_INTERVAL', '10'))
    except Exception:
        display_interval = 10

    # initialize so first snapshot happens after snapshot_interval
    last_snapshot = time.time()

    while True:
        trades = binance_client.get_futures_trades(client)
        positions = binance_client.get_futures_positions(client)
        pnl_per_pair, total_pnl = pnl_calculator.calculate_all_pnl(trades, positions)

        # update console dashboard frequently
        display.show_dashboard(pnl_per_pair, total_pnl)

        # save snapshot only if enough time passed
        now = time.time()
        if (now - last_snapshot) >= snapshot_interval:
            try:
                data_logger.save_snapshot(trades, positions, pnl_per_pair, total_pnl)
                last_snapshot = now
            except Exception as e:
                print(f"Error guardando snapshot: {e}")

        time.sleep(display_interval)


if __name__ == "__main__":
    main()