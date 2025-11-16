# Proyecto: Paper-trading global (Objetivos y criterios)

Propósito: ejecutar pruebas de paper-trading (simulación) sobre *todos* los pares y *todas* las temporalidades relevantes usando la estrategia existente, y visualizar en tiempo real series de PnL por par y un gráfico agregado de PnL total. El objetivo es poder comparar rendimiento por par y timeframe, simultáneamente, de forma 'moment-to-moment'.

Objetivos concretos
- Ejecutar backtests en batch (scan) sobre todos los símbolos negociables (filtrados por USDT) y múltiples timeframes (`1m,5m,15m,1h,4h,1d`).
- Guardar resultados incrementalmente en `data/sim_scan_results.jsonl` (ya lo hace `scan_engine`).
- Agregar un proceso/servicio que agregue resultados por símbolo y genere series temporales PnL por par (archivo JSON/JSONL en `data/reports/`).
- Visualización en vivo: exponer las series para que el dashboard (o una herramienta externa) pueda dibujar líneas por par y una línea agregada de profit total, actualizada frecuentemente.
- Paper-trading: ejecutar la lógica en modo simulador (`sim_engine`) o con `BINANCE_MODE=testnet` para signals en tiempo real.

Criterios de éxito (medibles)
- Poder iniciar un scan que cubra N símbolos × M timeframes y ver resultados incrementales en `data/sim_scan_results.jsonl`.
- Poder ejecutar `scripts/aggregate_pair_progress.py` para producir `data/reports/pair_progress.json` con la serie PnL por par lista para gráficas.
- Dashboard capaz de mostrar (a) total PnL agregado y (b) líneas PnL por par actualizadas al menos cada 10s.
- Tests automáticos que validen la integridad de los archivos producidos (JSON bien formado, claves esperadas).

Notas operativas
- Respeta `trading_config.EXEC_CONCURRENCY` y throttle al lanzar el scan para no golpear la API si `DISABLE_BINANCE_API` está desactivado.
- Para desarrollo rápido y debugging, usar `max_symbols` y `cache_ttl` reducidos.
- Agregar `TOP_N` o filtros para priorizar símbolos si la ejecución completa es demasiado lenta.

Siguiente pasos técnicos (prioridad)
1. `scripts/launch_full_scan_all_pairs.py` — script para lanzar `scan_engine.start_scan` con parámetros por defecto y flags CLI (limit, throttle, tfs).
2. `scripts/aggregate_pair_progress.py` — lee `data/sim_scan_results.jsonl` y `data/pnl_snapshots.jsonl`, arma `data/reports/pair_progress.json` y `data/reports/pair_progress.jsonl` (una línea por timestamp)
3. Añadir endpoints en `app.py` para servir `data/reports/pair_progress.json` o un WebSocket para streaming (después de validar agregador).

Si este plan te parece bien, procedo a crear los scripts (1) y (2) ahora.
