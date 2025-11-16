import os
os.environ['DISABLE_BINANCE_API'] = '1'
import unittest
from unittest import mock

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import binance_real_trading as br


class TradingViewSignalTests(unittest.TestCase):
    @mock.patch('binance_real_trading.requests.get')
    def test_signal_skipped_if_not_in_top_pairs(self, mock_get):
        # Simulate local API returning top pairs without BTCUSDT
        mock_get.return_value = mock.Mock(status_code=200, json=lambda: {'pairs': [{'symbol': 'ETHUSDT'}]})
        sig = {'symbol': 'BTCUSDT', 'action': 'BUY', 'trigger_price': 100}
        res = br.process_tradingview_signal(sig)
        self.assertIn(res.get('status'), ('skipped', 'error', 'ok'))
        # Expected 'skipped' because symbol not in top list
        self.assertEqual(res.get('status'), 'skipped')

    @mock.patch('binance_real_trading.requests.get')
    def test_signal_places_order_when_allowed(self, mock_get):
        # Simulate local API returning top pairs including BTCUSDT
        mock_get.return_value = mock.Mock(status_code=200, json=lambda: {'pairs': [{'symbol': 'BTCUSDT'}]})

        # Patch get_open_positions to return no open positions
        with mock.patch('binance_real_trading.get_open_positions', return_value={'status': 'ok', 'positions': []}):
            # Patch _get_symbol_info to minimal info
            with mock.patch('binance_real_trading._get_symbol_info', return_value={'symbols': []}):
                # Patch place_order_with_stops to return success
                with mock.patch('binance_real_trading.place_order_with_stops', return_value={'status': 'ok', 'message': 'placed'} ) as mock_place:
                    sig = {'symbol': 'BTCUSDT', 'action': 'BUY', 'trigger_price': 100, 'order': {'amount': 0}}
                    res = br.process_tradingview_signal(sig)
                    self.assertIsInstance(res, dict)
                    # ensure our place_order_with_stops was called
                    self.assertTrue(mock_place.called)


if __name__ == '__main__':
    unittest.main()
