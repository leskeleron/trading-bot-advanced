import os
os.environ['DISABLE_BINANCE_API'] = '1'
import unittest
from unittest import mock

# Ensure repo root is importable
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import binance_real_trading as br


class DummyResponse:
    def __init__(self, status_code=200, json_data=None, text=''):
        self.status_code = status_code
        self._json = json_data or {}
        self.text = text

    def json(self):
        return self._json

    def raise_for_status(self):
        if not (200 <= self.status_code < 300):
            raise Exception(f"HTTP {self.status_code}")


class BinanceRealTradingTests(unittest.TestCase):
    @mock.patch('binance_real_trading.requests.get')
    def test__get_symbol_info_returns_symbol(self, mock_get):
        # Simulate exchangeInfo containing symbol
        mock_get.return_value = DummyResponse(200, json_data={'symbols': [{'symbol': 'BTCUSDT'}]})
        info = br._get_symbol_info('BTCUSDT')
        self.assertIsInstance(info, dict)

    def test__quantize_price_rounding(self):
        # tick size 0.01 -> 2 decimals
        p = 123.4567
        q = br._quantize_price(p, '0.01')
        self.assertEqual(q, 123.45)

    def test_generate_signature_consistent(self):
        params = {'a': 1, 'b': 2}
        sig1 = br.generate_signature(params, 'secret')
        sig2 = br.generate_signature(params, 'secret')
        self.assertEqual(sig1, sig2)

    @mock.patch('binance_real_trading.requests.post')
    @mock.patch.dict(os.environ, {'BINANCE_API_KEY': 'k', 'BINANCE_API_SECRET': 's'})
    def test_make_binance_request_handles_error(self, mock_post):
        # Simulate non-200 response
        mock_post.return_value = DummyResponse(400, json_data={'msg': 'error'})
        res = br.make_binance_request('POST', '/some/endpoint', params={'x': 1})
        self.assertIsInstance(res, dict)
        self.assertIn('status', res)


if __name__ == '__main__':
    unittest.main()
