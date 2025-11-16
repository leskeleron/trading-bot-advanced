import urllib.request
import json

base = 'http://127.0.0.1:5000'

def post(path, body):
    url = base + path
    data = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(path, '=>', resp.read().decode())
    except Exception as e:
        try:
            if hasattr(e, 'read'):
                print(path, 'HTTP error =>', e.read().decode())
            else:
                print(path, 'Error =>', e)
        except Exception:
            print(path, 'Error =>', e)

# Stop
post('/api/live_trade/stop', {})
# Start (empty body -> ALL, leverage will default to trading_config.LEVERAGE)
post('/api/live_trade/start', {})
