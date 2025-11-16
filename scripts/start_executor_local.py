import urllib.request
import json

url = 'http://127.0.0.1:5000/api/live_trade/start'
req = urllib.request.Request(url, data=b'{}', headers={'Content-Type': 'application/json'})
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
        print('Response:', body)
except Exception as e:
    # try to print HTTP response body if available
    try:
        if hasattr(e, 'read'):
            print('HTTP error response:', e.read().decode('utf-8'))
        else:
            print('Error calling start endpoint:', e)
    except Exception:
        print('Error calling start endpoint:', e)
