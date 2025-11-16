#!/usr/bin/env python
import requests
import time
import json

time.sleep(2)  # Wait for server to start

try:
    r = requests.get('http://127.0.0.1:5000/api/sim_positions', timeout=5)
    print(f"Status Code: {r.status_code}")
    print(f"Response:\n{json.dumps(r.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
