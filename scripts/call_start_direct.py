import importlib.util
import sys
from pathlib import Path

mod_path = Path(__file__).resolve().parents[1] / 'live_executor.py'
proj_root = str(Path(__file__).resolve().parents[1])
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
spec = importlib.util.spec_from_file_location('live_executor', str(mod_path))
le = importlib.util.module_from_spec(spec)
sys.modules['live_executor'] = le
spec.loader.exec_module(le)

try:
    # Stop any running executor first
    try:
        le.stop_live_execution()
    except Exception:
        pass

    tf_list = ['1m','5m','15m','1h','4h','1d']
    # start with Top-N to reduce load (adjustable)
    res = le.start_live_execution(symbols='ALL', strategy_name='strategy_weighted', timeframe='1h', timeframes=tf_list, throttle_sec=0.3, leverage=getattr(__import__('trading_config'), 'LEVERAGE', 20), top_n=100)
    print('Result:', res)
except Exception as e:
    import traceback
    traceback.print_exc()
    print('Exception:', e)
