"""
Flask Dashboard for Trading System
Visualiza estado del sistema en tiempo real
"""
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import os
import json
import threading
import time
from datetime import datetime
import uuid

# Importar módulos del sistema
import sim_engine
import live_executor
import trading_config
import live_runs

app = Flask(__name__)
app.config['SECRET_KEY'] = 'trading-dashboard-secret-key-2024'
socketio = SocketIO(app, cors_allowed_origins="*")

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

# Background thread para actualizar dashboard
update_thread = None
update_running = False
# watchers for real-time run logs: map (sid, run_id) -> (thread, stop_event)
run_log_watchers = {}
run_log_watchers_lock = threading.Lock()


def background_updater():
	"""Thread que envía actualizaciones al dashboard cada 5 segundos."""
	global update_running
	while update_running:
		try:
			# Obtener estado actual
			state = sim_engine.load_state()
			exec_state = live_executor.get_executor_state()
            
			# Calcular PnL por símbolo
			pnl_summary = sim_engine.get_pnl_summary_by_symbol_timeframe(use_price_lookup=False)
            
			# Preparar datos para el dashboard
			dashboard_data = {
				'timestamp': datetime.utcnow().isoformat(),
				'equity': state.get('equity', 0),
				'initial_equity': state.get('initial_equity', 0),
				'total_pnl': state.get('equity', 0) - state.get('initial_equity', 0),
				'positions_count': len(state.get('positions', {})),
				'trades_count': len(state.get('trades', [])),
				'executor': {
					'running': exec_state.get('running', False),
					'signals_generated': exec_state.get('signals_generated', 0),
					'trades_executed': exec_state.get('trades_executed', 0),
					'status_msg': exec_state.get('status_msg', 'Idle')
				},
				'pnl_by_symbol': list(pnl_summary.values())[:20]  # Top 20
			}
            
			# Emitir actualización vía SocketIO
			socketio.emit('dashboard_update', dashboard_data)
            
		except Exception as e:
			print(f"Error en background updater: {e}")
        
		time.sleep(5)



@app.route('/')
def index():
	"""Página principal - dashboard."""
	return render_template('dashboard_definitivo_v2.html')


@app.route('/dashboard_live_minute')
def dashboard_live_minute():
	"""Dashboard live por minuto - como antes."""
	return render_template('dashboard_live_minute.html')


@app.route('/dashboard')
def dashboard_unified():
	"""Unified comprehensive dashboard - everything in one page."""
	return render_template('dashboard_unified.html')


@app.route('/backtest')
def backtest_page():
	return render_template('backtest.html')


@app.route('/live_runs')
def live_runs_page():
	return render_template('live_run.html')


@app.route('/selector')
def selector_page():
	return render_template('selector.html')


@app.route('/api/state')
def get_state():
	"""API: Obtener estado completo del sistema."""
	try:
		state = sim_engine.load_state()
		exec_state = live_executor.get_executor_state()
		pnl_summary = sim_engine.get_pnl_summary_by_symbol_timeframe(use_price_lookup=False)
        
		return jsonify({
			'status': 'ok',
			'simulator': {
				'equity': state.get('equity', 0),
				'initial_equity': state.get('initial_equity', 0),
				'total_pnl': state.get('equity', 0) - state.get('initial_equity', 0),
				'positions': state.get('positions', {}),
				'trades': state.get('trades', [])[-50:],  # Últimos 50
				'leverage': state.get('leverage', 1),
				'fee_rate': state.get('fee_rate', 0.0004)
			},
			'executor': exec_state,
			'pnl_by_symbol': list(pnl_summary.values()),
			'config': {
				'total_capital': trading_config.TOTAL_CAPITAL,
				'trade_size': trading_config.TRADE_SIZE,
				'max_trades': trading_config.MAX_TRADES,
				'leverage': trading_config.LEVERAGE,
				'timeframe': trading_config.TIMEFRAME,
				'strategy': trading_config.STRATEGY,
				'pairs': trading_config.PAIRS,
				'raptor_mini_enabled': getattr(trading_config, 'RAPTOR_MINI_ENABLED', False)
			}
		})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500



@app.route('/api/executor/start', methods=['POST'])
def start_executor():
	"""API: Iniciar live executor."""
	try:
		data = request.json or {}
		symbols = data.get('symbols', trading_config.PAIRS)
		strategy = data.get('strategy', trading_config.STRATEGY)
		timeframe = data.get('timeframe', trading_config.TIMEFRAME)
        
		result = live_executor.start_live_execution(
			symbols=symbols,
			strategy_name=strategy,
			timeframe=timeframe,
			leverage=trading_config.LEVERAGE,
			position_size_pct=trading_config.POSITION_SIZE_PCT
		)
        
		return jsonify(result)
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/executor/stop', methods=['POST'])
def stop_executor():
	"""API: Detener live executor."""
	try:
		result = live_executor.stop_live_execution()
		return jsonify(result)
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/simulator/reset', methods=['POST'])
def reset_simulator():
	"""API: Resetear simulador."""
	try:
		data = request.json or {}
		equity = data.get('equity', trading_config.TOTAL_CAPITAL)
		state = sim_engine.reset_state(equity)
		return jsonify({'status': 'ok', 'state': state})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/leaderboard')
def get_leaderboard():
	"""API: Obtener leaderboard de pares."""
	try:
		leaderboard_file = os.path.join(DATA_DIR, 'leaderboard.json')
		if os.path.exists(leaderboard_file):
			with open(leaderboard_file, 'r', encoding='utf-8') as f:
				data = json.load(f)
				return jsonify({'status': 'ok', 'data': data})
		else:
			return jsonify({'status': 'ok', 'data': {'rows': []}})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/scan_status')
def get_scan_status():
	"""API: Estado del scan engine."""
	try:
		scan_file = os.path.join(DATA_DIR, 'scan_state.json')
		if os.path.exists(scan_file):
			with open(scan_file, 'r', encoding='utf-8') as f:
				scan_state = json.load(f)
		else:
			scan_state = {'running': False, 'progress': 0, 'completed': 0, 'total_tasks': 0}
		return jsonify({'scan_state': scan_state})
	except Exception as e:
		return jsonify({'scan_state': {'running': False, 'error': str(e)}})


@app.route('/api/scan_results')
def api_scan_results():
	"""API: Obtener últimos resultados del scan (JSONL)."""
	try:
		last = int(request.args.get('last', 1000))
		import scan_engine
		results = scan_engine.fetch_results(last_n=last)
		return jsonify({'status': 'ok', 'results': results})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/backtest/start', methods=['POST'])
def api_backtest_start():
	"""Start a named backtest run. Returns run_id."""
	try:
		data = request.json or {}
		symbols = data.get('symbols', None)
		timeframes = data.get('timeframes', ['1h'])
		strategy = data.get('strategy', 'strategy_weighted')
		limit = int(data.get('limit', 500))
		max_workers = int(data.get('max_workers', 4))
		throttle_sec = float(data.get('throttle_sec', 0.5))
		cache_ttl = int(data.get('cache_ttl', 3600))
		use_atr_exits = bool(data.get('use_atr_exits', True))

		run_id = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:6]
		run_params = {
			'symbols': symbols,
			'timeframes': timeframes,
			'strategy': strategy,
			'limit': limit,
			'max_workers': max_workers,
			'throttle_sec': throttle_sec,
			'cache_ttl': cache_ttl,
			'use_atr_exits': use_atr_exits
		}

		import scan_engine

		res = scan_engine.start_scan(
			symbols=symbols,
			timeframes=timeframes,
			strategy_module_name=strategy,
			limit=limit,
			use_atr_exits=use_atr_exits,
			position_size_pct=float(data.get('position_size_pct', 0.01)),
			atr_stop_mult=float(data.get('atr_stop_mult', 1.5)),
			atr_take_mult=float(data.get('atr_take_mult', 3.0)),
			throttle_sec=throttle_sec,
			max_symbols=int(data.get('max_symbols', 0)) or None,
			max_workers=max_workers,
			cache_ttl=cache_ttl,
			run_id=run_id,
			run_params=run_params
		)

		return jsonify({'status': 'ok', 'run_id': run_id, 'scan_response': res})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/backtest/list')
def api_backtest_list():
	try:
		import scan_engine
		runs = scan_engine.list_backtests()
		return jsonify({'status': 'ok', 'runs': runs})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/backtest/<run_id>/results')
def api_backtest_results(run_id):
	try:
		last = int(request.args.get('last', 1000))
		import scan_engine
		results = scan_engine.fetch_backtest_results(run_id, last_n=last)
		return jsonify({'status': 'ok', 'results': results})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/sim_positions')
def api_sim_positions():
	"""API: Obtener posiciones actuales del simulador."""
	try:
		st = sim_engine.load_state()
		return jsonify({'status': 'ok', 'positions': st.get('positions', {})})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/sim_bulk_run', methods=['POST'])
def api_sim_bulk_run():
	"""API: Lanzar un scan masivo (start_scan via scan_engine).
	Body parameters accepted: start_scan (bool), symbols (list|null), timeframes (list),
	strategy, max_symbols, max_workers, throttle_sec, limit, use_atr_exits, atr_stop_mult, atr_take_mult
	"""
	try:
		data = request.json or {}
		if not data.get('start_scan'):
			return jsonify({'status': 'ok', 'message': 'no action requested'})

		symbols = data.get('symbols', None)
		timeframes = data.get('timeframes', ['1h'])
		strategy = data.get('strategy', 'strategy_weighted')
		max_symbols = data.get('max_symbols', None)
		max_workers = data.get('max_workers', 4)
		throttle_sec = float(data.get('throttle_sec', 0.5))
		limit = int(data.get('limit', 500))
		use_atr_exits = bool(data.get('use_atr_exits', True))
		atr_stop_mult = float(data.get('atr_stop_mult', 1.5))
		atr_take_mult = float(data.get('atr_take_mult', 3.0))
		cache_ttl = int(data.get('cache_ttl', 3600))

		import scan_engine
		res = scan_engine.start_scan(
			symbols=symbols,
			timeframes=timeframes,
			strategy_module_name=strategy,
			limit=limit,
			use_atr_exits=use_atr_exits,
			position_size_pct=float(data.get('position_size_pct', 0.01)),
			atr_stop_mult=atr_stop_mult,
			atr_take_mult=atr_take_mult,
			throttle_sec=throttle_sec,
			max_symbols=max_symbols,
			max_workers=max_workers,
			cache_ttl=cache_ttl
		)
		return jsonify(res)
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/stop_scan', methods=['POST'])
def api_stop_scan():
	try:
		import scan_engine
		scan_engine.stop_scan()
		return jsonify({'status': 'ok', 'message': 'scan stop requested'})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_trade/start', methods=['POST'])
def api_live_trade_start():
	"""API: Iniciar live trading con múltiples timeframes."""
	try:
		data = request.json or {}
		timeframes = data.get('timeframes', ['1h'])
		if isinstance(timeframes, str):
			timeframes = [timeframes]
        
		top_n = data.get('top_n', None)
		symbols = data.get('symbols', trading_config.PAIRS)
        
		result = live_executor.start_live_execution(
			symbols=symbols,
			strategy_name=trading_config.STRATEGY,
			timeframes=timeframes,
			leverage=trading_config.LEVERAGE,
			position_size_pct=trading_config.POSITION_SIZE_PCT,
			top_n=top_n
		)
        
		return jsonify(result)
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_trade/stop', methods=['POST'])
def api_live_trade_stop():
	"""API: Detener live trading."""
	try:
		result = live_executor.stop_live_execution()
		return jsonify(result)
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_trade/status')
def api_live_trade_status():
	"""API: Estado del live executor."""
	try:
		result = live_executor.get_live_status()
		return jsonify(result)
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_runs/start', methods=['POST'])
def api_live_runs_start():
	"""Start an isolated live run (process-based)."""
	try:
		data = request.json or {}
		params = data.copy()
		res = live_runs.start_live_run(params)
		return jsonify({'status': 'ok', 'run': res})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_runs/stop', methods=['POST'])
def api_live_runs_stop():
	try:
		data = request.json or {}
		run_id = data.get('run_id')
		if not run_id:
			return jsonify({'status': 'error', 'message': 'run_id required'}), 400
		res = live_runs.stop_live_run(run_id)
		return jsonify({'status': 'ok', 'result': res})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_runs/list')
def api_live_runs_list():
	try:
		runs = live_runs.list_live_runs()
		return jsonify({'status': 'ok', 'runs': runs})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_runs/<run_id>/status')
def api_live_runs_status(run_id):
	try:
		st = live_runs.get_run_status(run_id)
		return jsonify({'status': 'ok', 'run': st})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_runs/<run_id>/logs')
def api_live_runs_logs(run_id):
	try:
		tail = int(request.args.get('tail', 200))
		txt = live_runs.read_run_log(run_id, tail_lines=tail)
		if txt is None:
			return jsonify({'status': 'error', 'message': 'no_log'}), 404
		return app.response_class(txt, mimetype='text/plain')
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/live_runs/<run_id>/state')
def api_live_runs_state(run_id):
	try:
		st = live_runs.read_run_state_file(run_id)
		if st is None:
			return jsonify({'status': 'error', 'message': 'no_state'}), 404
		return jsonify({'status': 'ok', 'state': st})
	except Exception as e:
		return jsonify({'status': 'error', 'message': str(e)}), 500


@socketio.on('connect')
def handle_connect():
	"""Cliente conectado."""
	print(f'Cliente conectado: {request.sid}')
	emit('connected', {'message': 'Conectado al dashboard'})


@socketio.on('disconnect')
def handle_disconnect():
	"""Cliente desconectado."""
	print(f'Cliente desconectado: {request.sid}')
	# cleanup any run log watchers for this sid
	sid = request.sid
	to_stop = []
	with run_log_watchers_lock:
		for (wsid, run_id), (thr, evt) in list(run_log_watchers.items()):
			if wsid == sid:
				to_stop.append((wsid, run_id))
	for key in to_stop:
		with run_log_watchers_lock:
			thr, evt = run_log_watchers.pop(key, (None, None))
		if evt:
			try:
				evt.set()
			except Exception:
				pass


@socketio.on('request_update')
def handle_request_update():
	"""Cliente solicita actualización manual."""
	try:
		state = sim_engine.load_state()
		exec_state = live_executor.get_executor_state()
		pnl_summary = sim_engine.get_pnl_summary_by_symbol_timeframe(use_price_lookup=False)
        
		dashboard_data = {
			'timestamp': datetime.utcnow().isoformat(),
			'equity': state.get('equity', 0),
			'initial_equity': state.get('initial_equity', 0),
			'total_pnl': state.get('equity', 0) - state.get('initial_equity', 0),
			'positions_count': len(state.get('positions', {})),
			'trades_count': len(state.get('trades', [])),
			'executor': {
				'running': exec_state.get('running', False),
				'signals_generated': exec_state.get('signals_generated', 0),
				'trades_executed': exec_state.get('trades_executed', 0),
				'status_msg': exec_state.get('status_msg', 'Idle')
			},
			'pnl_by_symbol': list(pnl_summary.values())[:20]
		}
        
		emit('dashboard_update', dashboard_data)
	except Exception as e:
		emit('error', {'message': str(e)})


def _tail_run_log_and_emit(run_id, sid, stop_event, poll_interval=1.0):
	"""Tail per-run log file and emit new lines to the requesting socket id."""
	try:
		run_dir = os.path.join(DATA_DIR, 'live_runs', run_id)
		log_path = os.path.join(run_dir, 'live_exec.log')
		if not os.path.exists(log_path):
			socketio.emit('run_log', {'run_id': run_id, 'line': 'NO_LOG_FILE'}, room=sid)
			return
		with open(log_path, 'r', encoding='utf-8', errors='replace') as f:
			# seek to end
			f.seek(0, os.SEEK_END)
			while not stop_event.is_set():
				line = f.readline()
				if line:
					socketio.emit('run_log', {'run_id': run_id, 'line': line}, room=sid)
				else:
					time.sleep(poll_interval)
	except Exception as e:
		try:
			socketio.emit('run_log', {'run_id': run_id, 'line': f'ERROR: {e}\n'}, room=sid)
		except Exception:
			pass
	finally:
		try:
			socketio.emit('run_log_ended', {'run_id': run_id}, room=sid)
		except Exception:
			pass


@socketio.on('subscribe_run_logs')
def socket_subscribe_run_logs(data):
	"""Client asks to subscribe to run logs by run_id. Will start a tail thread per-sid+run."""
	run_id = data.get('run_id')
	sid = request.sid
	key = (sid, run_id)
	# prevent duplicate watchers
	with run_log_watchers_lock:
		if key in run_log_watchers:
			emit('run_log_subscribed', {'run_id': run_id, 'message': 'already_subscribed'})
			return
		stop_event = threading.Event()
		thr = threading.Thread(target=_tail_run_log_and_emit, args=(run_id, sid, stop_event), daemon=True)
		run_log_watchers[key] = (thr, stop_event)
		thr.start()
	emit('run_log_subscribed', {'run_id': run_id, 'message': 'subscribed'})


@socketio.on('unsubscribe_run_logs')
def socket_unsubscribe_run_logs(data):
	run_id = data.get('run_id')
	sid = request.sid
	key = (sid, run_id)
	with run_log_watchers_lock:
		item = run_log_watchers.pop(key, None)
	if item:
		thr, evt = item
		try:
			evt.set()
		except Exception:
			pass
	emit('run_log_unsubscribed', {'run_id': run_id})


def start_background_updater():
	"""Inicia el thread de actualización en background."""
	global update_thread, update_running
	if not update_running:
		update_running = True
		update_thread = threading.Thread(target=background_updater, daemon=True)
		update_thread.start()
		print("✅ Background updater iniciado")


if __name__ == '__main__':
	print("=" * 60)
	print("DASHBOARD DE TRADING - Sistema en Tiempo Real")
	print("=" * 60)
	print(f"Iniciando servidor en http://127.0.0.1:5000")
	print("Presiona Ctrl+C para detener")
	print("=" * 60)
    
	# Iniciar updater en background
	start_background_updater()
    
	# Iniciar servidor Flask
	socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)

