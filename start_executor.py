#!/usr/bin/env python3
"""
Simple script to start the live executor
"""

import requests
import json

url = 'http://127.0.0.1:5000/api/live_trade/start'

payload = {
    'timeframes': ['1m', '5m', '15m'],
    'top_n': 20
}

print("Enviando solicitud al servidor...")
print(f"URL: {url}")
print(f"Payload: {json.dumps(payload, indent=2)}")

try:
    response = requests.post(url, json=payload, timeout=10)
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Executor iniciado: {data}")
    else:
        print(f"\n❌ Error: {response.status_code}")
except Exception as e:
    print(f"❌ Error en la conexión: {e}")
