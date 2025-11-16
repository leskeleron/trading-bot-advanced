"""
3Commas API Configuration
Store your API credentials here (KEEP PRIVATE!)
"""

# Obtén estas credenciales desde: https://3commas.io/api_access
THREE_COMMAS_API_KEY = "TU_API_KEY_AQUI"
THREE_COMMAS_API_SECRET = "TU_API_SECRET_AQUI"

# Clave de señal para verificación (del webhook JSON que enviaste)
SIGNAL_SECRET = "eyJhbGciOiJIUzI1NiJ9.eyJzaWduYWxzX3NvdXJjZV9pZCI6NDU0NTN9.hdj2taR4NQaMjvpmgfcoH4GDcZyuyPsHKfcna6g44-M"

# Configuración de trading en 3Commas
THREE_COMMAS_CONFIG = {
    "account_id": None,  # Se obtiene automáticamente
    "exchange": "binance",  # Tu exchange conectado
    "bot_id": None,  # ID del bot si usas uno específico
    "leverage": 20,  # Apalancamiento máximo permitido
    "deal_start_condition": "time",  # or "price"
    "use_market_orders": True,
}

# Configuración de riesgo
RISK_CONFIG = {
    "max_position_size_usd": 50,  # Máximo por operación en USD
    "max_open_positions": 10,  # Máximo de posiciones abiertas
    "take_profit_percent": 10,  # TP automático: 10%
    "stop_loss_percent": 5,  # SL automático: 5%
}

print("""
⚠️  CONFIGURACIÓN 3COMMAS
═══════════════════════════════════════════════════════════
Para activar trading en REAL:

1. Ve a: https://3commas.io/api_access
2. Crea nuevas credenciales API con permisos:
   ✓ Create/Update/Delete Deals
   ✓ Read Account Info
   ✓ Read Bot Status
   
3. Copia tu API Key y API Secret en este archivo
4. Asegúrate de que tu cuenta tiene Binance conectada
5. Reinicia el servicio

═══════════════════════════════════════════════════════════
⚠️  GUARDA ESTE ARCHIVO CON SEGURIDAD - CONTIENE CREDENCIALES
""")
