# Monitor de PnL en futuros de Binance

## Requisitos

- Python 3.8+
- Instala dependencias:
  ```
  pip install -r requirements.txt
  ```
- Crea archivo `.env` en la raíz:
  ```
  BINANCE_API_KEY=tu_clave
  BINANCE_API_SECRET=tu_secreto
  ```

## Uso

```
python main.py
```

El tablero se actualizará cada 10 segundos, mostrando el profit real y flotante de cada par y el total.

## Datos y análisis

El proyecto guarda snapshots periódicos para permitir análisis y comparativas posteriores.

- Archivo principal de snapshots (una línea JSON por snapshot): `data/pnl_snapshots.jsonl`
- Datos raw por snapshot en: `data/raw/<timestamp>_trades.json` y `data/raw/<timestamp>_positions.json`

Ejemplo rápido para leer los snapshots en Python:

```python
import json

with open('data/pnl_snapshots.jsonl', 'r', encoding='utf-8') as f:
  snapshots = [json.loads(line) for line in f if line.strip()]

for s in snapshots[-10:]:
  print(s['timestamp'], s['total_pnl'])
```

Los archivos raw contienen los arrays completos de trades y posiciones por timestamp y te permiten reconstruir métricas adicionales.

## Organización y scripts útiles

Estructura relevante:

- `main.py` - loop principal que muestra el dashboard y guarda snapshots cada 10s.
- `data/` - carpeta donde se guardan `pnl_snapshots.jsonl` y `raw/`.
- `scripts/export_csv.py` - exporta `data/pnl_snapshots.jsonl` a `data/pnl_snapshots.csv`.
- `scripts/run_monitor.ps1` - helper para iniciar el monitor en background en Windows PowerShell (redirecciona logs a `data/monitor.log`).
- `scripts/export_csv_expanded.py` - exporta `data/pnl_snapshots.jsonl` a `data/pnl_snapshots_expanded.csv` con columnas por par.
- `scripts/plot_pnl.py` - genera `data/pnl_plot.html` y opcionalmente PNGs; soporta `--top` para mostrar solo los top-N pares.
- `scripts/generate_daily_reports.py` - exporta CSV expandido, genera plot HTML y PNGs y los coloca en `data/reports/<YYYY-MM-DD>/`.
 - `scripts/schedule_reports.ps1` - crea una tarea programada (schtasks) que ejecutará `scripts/generate_daily_reports.py` cada hora. Ejecuta con PowerShell como Administrador para registrar la tarea.

## Configuración de frecuencia de snapshots

Por defecto el monitor guarda snapshots cada 1 hora. Puedes cambiar este comportamiento mediante la variable de entorno `SNAPSHOT_INTERVAL` (segundos). Por ejemplo, para ejecutar snapshots cada 3600 segundos (1 hora) está configurado por defecto.

También puedes ajustar la frecuencia de actualización del dashboard (consola) con `DISPLAY_INTERVAL` (segundos). Por ejemplo, para actualizar cada 10 segundos:

```powershell
setx SNAPSHOT_INTERVAL 3600
setx DISPLAY_INTERVAL 10
```

Después de cambiar variables de entorno, reinicia el monitor para que tomen efecto.

Cómo exportar a CSV:

```powershell
python scripts/export_csv.py
```

Cómo iniciar el monitor en background (Windows PowerShell):

```powershell
.\scripts\run_monitor.ps1
```

El CSV resultante tendrá las columnas: `timestamp`, `total_pnl`, `trades_count`, `positions_count`, `pnl_per_pair` (como JSON string).

## Seguridad

Nunca publiques tus claves ni las envíes por canales inseguros.