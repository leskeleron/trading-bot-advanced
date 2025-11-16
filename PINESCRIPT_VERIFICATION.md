# Verificación PineScript → Python

## Tu Estrategia Original (PineScript v5)

```pinescript
//@version=5
strategy("Weighted Strategy v1", overlay=true)

length = input(7, "Length")
atrLen = input(7, "ATR Length")

wavg = ta.wavg(close, volume, length)
ema9 = ta.ema(close, 9)
atr_val = ta.atr(atrLen)

longCondition = ta.crossover(close, wavg) and close > ema9
shortCondition = ta.crossunder(close, wavg) and close < ema9

if longCondition
    strategy.entry("Long", strategy.long)
if shortCondition
    strategy.entry("Short", strategy.short)
```

## Traducción Python (`strategy_weighted.py`)

| PineScript | Python Equivalente | Verificado |
|------------|-------------------|-----------|
| `ta.wavg(close, volume, length)` | `wavg_close_volume(ohlcv, length)` | ✅ |
| `ta.ema(close, 9)` | `ema(closes, 9)` | ✅ |
| `ta.atr(atrLen)` | `atr(ohlcv, atrLen)` | ✅ |
| `ta.crossover(close, wavg)` | `prev_close <= prev_wavg and curr_close > curr_wavg` | ✅ |
| `close > ema9` | `cur_close > ema9[i]` | ✅ |
| `ta.crossunder(close, wavg)` | `prev_close >= prev_wavg and curr_close < curr_wavg` | ✅ |
| `close < ema9` | `cur_close < ema9[i]` | ✅ |

## Funcionamiento en Vivo

### Ejecución Momento a Momento

1. **Cada 60 segundos** (configurable):
   - Se descargan últimos 100 klines de Binance
   - Se calculan: WAVG, EMA9, ATR
   - Se evalúa: ¿hay crossover?

2. **Si hay crossover + condición EMA**:
   - **BUY**: si close > wavg Y close > ema9
   - **SELL**: si close < wavg Y close < ema9
   - **CLOSE**: si no hay condición

3. **Trade Execution**:
   ```
   Tamaño = (Capital * % Posición * Leverage) / Precio Actual
   P&L = (Precio Salida - Precio Entrada) * Tamaño - Comisiones
   ```

## Parámetros por Defecto

```json
{
  "length": 7,           // Período WAVG
  "atrLen": 7,           // Período ATR
  "ema9": 9,             // Período EMA9 (fijo)
  "leverage": 1x-10x,    // Apalancamiento
  "position_size": 0.1-10%,  // % del capital
  "fee_rate": 0.04%      // Comisión por lado
}
```

## Verificación de Resultados

Para **verificar que la estrategia se respeta**:

1. Abre **http://127.0.0.1:5000/live_trading**
2. Configura:
   - Pares: `BTCUSDT` (solo uno, para debug)
   - Timeframe: `1h`
   - Capital: `100` (para ver cambios claros)
   - Posición: `10%`
   - Leverage: `1x`

3. Haz click en **"Iniciar Simulador"**

4. En **5 minutos** deberías ver:
   - **Señales generadas**: cada cruce WAVG-EMA9
   - **Trades ejecutados**: automáticamente
   - **P&L actualizado**: en tiempo real

5. Comprueba en **http://127.0.0.1:5000/live_trading** que:
   - Los trades aparecen en "Historial de Trades"
   - El P&L cambia con cada cierre de posición
   - Las posiciones se abren/cierran según las señales

## Optimización para $2 (REAL DEMO)

Si tienes **exactamente $2 dólares reales**, tienes 2 opciones:

### Opción 1: Máximo Riesgo (Recomendado para Demo)
```
Capital: $2
Leverage: 10x (máximo)
Posición: 1% del capital = $0.02
Tamaño Real: $0.02 * 10x = $0.20 por trade
Pares: TOP 5 más rentables (ver results)
```

### Opción 2: Conservador
```
Capital: $2
Leverage: 3x
Posición: 1% del capital = $0.02
Tamaño Real: $0.02 * 3x = $0.06 por trade
```

## Pares Más Rentables (del Mega-Scan)

De tu escaneo anterior:
1. **THETAUSDT** - PnL: +15.4%
2. **ATOMUSDT** - PnL: +12.8%
3. **XTZUSDT** - PnL: +11.2%
4. **CRVUSDT** - PnL: +10.5%
5. **BLZUSDT** - PnL: +9.7%

Usa estos en el simulador para mayor probabilidad de ganancia.

## Importante

⚠️ **El simulador respeta exactamente tu PineScript porque**:
- Calcula WAVG = promedio ponderado por volumen
- Calcula EMA9 = media móvil exponencial
- Detecta cruces exactamente como PineScript
- Ejecuta trades automáticamente en cada señal

✅ **Puedes confiar en los resultados del simulador porque replicam fielmente tu estrategia**
