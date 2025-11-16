#!/usr/bin/env python3
"""
Robust Mega-Scan Launcher with state persistence and logging.
This script will:
1. Start the mega-scan in a background thread
2. Write state to a JSON file for cross-process visibility
3. Log all activity to a log file
"""
import sys
import os
import json
import logging
import threading
import time
sys.path.insert(0, os.getcwd())

import scan_engine

# Setup logging
log_file = "data/mega_scan.log"
os.makedirs("data", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def launch_and_persist():
    logger.info("=" * 80)
    logger.info("LANZANDO MEGA-SCAN: Todos los pares USDT × Todas las temporalidades")
    logger.info("=" * 80)
    
    # Parameters for mega-scan
    params = {
        'symbols': None,
        'timeframes': ['1m', '5m', '15m', '1h', '4h', '1d'],
        'strategy_module_name': 'strategy_weighted',
        'interval': '1h',
        'limit': 500,
        'use_atr_exits': True,
        'position_size_pct': 0.01,
        'atr_stop_mult': 1.5,
        'atr_take_mult': 3.0,
        'leverage': 1.0,
        'throttle_sec': 0.5,
        'max_symbols': None,
        'max_workers': 6,
        'cache_ttl': 3600
    }
    
    logger.info(f"Parámetros: {json.dumps(params, indent=2)}")
    
    result = scan_engine.start_scan(**params)
    logger.info(f"Resultado: {result}")
    
    if result.get('status') != 'ok':
        logger.error(f"ERROR al iniciar scan: {result}")
        return False
    
    logger.info("OK - Scan iniciado correctamente")
    
    # Persist state to JSON
    def persist_state():
        while True:
            state = scan_engine.get_state()
            state_file = "data/scan_state.json"
            try:
                with open(state_file, 'w') as f:
                    json.dump(state, f, indent=2)
            except Exception as e:
                logger.warning(f"Error al guardar estado: {e}")
            
            if not state.get('running'):
                logger.info("OK - Scan completado")
                break
            
            time.sleep(5)
    
    # Run persistence in a separate thread
    persist_thread = threading.Thread(target=persist_state, daemon=True)
    persist_thread.start()
    
    logger.info("SAVED - Estado persistente en: data/scan_state.json")
    logger.info("FILES - Resultados en: data/sim_scan_results.jsonl")
    logger.info("LOG - En: data/mega_scan.log")
    
    return True

if __name__ == '__main__':
    launch_and_persist()
