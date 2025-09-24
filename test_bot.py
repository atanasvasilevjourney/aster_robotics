"""
Unit tests for the Aster Trading Bot
Tests core functionality without making real API calls
"""

import unittest
import sys
import os
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

# Add the current directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from test_mock_apis import MockAsterAPI, MockMoonDevAPI
from test_config import *

class TestAsterTradingBot(unittest.TestCase):
    """Test cases for the Aster Trading Bot"""
    
    def setUp(self):
        """Set up test fixtures before each test method"""
        # Create mock APIs
        self.mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
        self.mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
        
        # Create test data directory
        os.makedirs(TEST_DATA_DIR, exist_ok=True)
    
    def tearDown(self):
        """Clean up after each test method"""
        # Clean up test files
        if os.path.exists(TEST_POSITIONS_FILE):
            os.remove(TEST_POSITIONS_FILE)
        if os.path.exists(TEST_DATA_DIR):
            os.rmdir(TEST_DATA_DIR)
    
    def test_mock_api_initialization(self):
        """Test that mock APIs initialize correctly"""
        self.assertIsNotNone(self.mock_aster_api)
        self.assertIsNotNone(self.mock_moondev_api)
        self.assertEqual(self.mock_aster_api.api_key, TEST_ASTER_API_KEY)
        self.assertEqual(self.mock_moondev_api.api_key, TEST_MOONDEV_API_KEY)
    
    def test_ticker_data_retrieval(self):
        """Test ticker data retrieval"""
        ticker = self.mock_aster_api.get_ticker_24hr(TEST_SYMBOL)
        self.assertIsNotNone(ticker)
        self.assertIn('lastPrice', ticker)
        self.assertIn('priceChangePercent', ticker)
        self.assertIn('volume', ticker)
    
    def test_orderbook_data_retrieval(self):
        """Test orderbook data retrieval"""
        orderbook = self.mock_aster_api.get_orderbook(TEST_SYMBOL)
        self.assertIsNotNone(orderbook)
        self.assertIn('bids', orderbook)
        self.assertIn('asks', orderbook)
        self.assertGreater(len(orderbook['bids']), 0)
        self.assertGreater(len(orderbook['asks']), 0)
    
    def test_account_info_retrieval(self):
        """Test account information retrieval"""
        account = self.mock_aster_api.get_account_info()
        self.assertIsNotNone(account)
        self.assertIn('availableBalance', account)
        self.assertIn('totalBalance', account)
    
    def test_order_placement(self):
        """Test order placement functionality"""
        order_result = self.mock_aster_api.place_order(
            TEST_SYMBOL, 'BUY', 'LIMIT', 0.1, 100.0
        )
        self.assertIsNotNone(order_result)
        self.assertIn('orderId', order_result)
        self.assertEqual(len(self.mock_aster_api.orders), 1)
    
    def test_order_cancellation(self):
        """Test order cancellation functionality"""
        # Place an order first
        order_result = self.mock_aster_api.place_order(
            TEST_SYMBOL, 'BUY', 'LIMIT', 0.1, 100.0
        )
        order_id = order_result['orderId']
        
        # Cancel the order
        cancel_result = self.mock_aster_api.cancel_order(TEST_SYMBOL, order_id)
        self.assertIsNotNone(cancel_result)
        self.assertEqual(cancel_result['status'], 'CANCELED')
    
    def test_liquidation_data_retrieval(self):
        """Test liquidation data retrieval"""
        liquidations = self.mock_moondev_api.get_liquidation_data(limit=10)
        self.assertIsNotNone(liquidations)
        self.assertIsInstance(liquidations, pd.DataFrame)
        self.assertGreater(len(liquidations), 0)
        self.assertIn('symbol', liquidations.columns)
        self.assertIn('side', liquidations.columns)
        self.assertIn('amount', liquidations.columns)
    
    def test_recent_liquidations(self):
        """Test recent liquidations retrieval"""
        recent_liqs = self.mock_moondev_api.get_recent_liquidations(minutes=5)
        self.assertIsNotNone(recent_liqs)
        self.assertIsInstance(recent_liqs, pd.DataFrame)
    
    def test_liquidation_stats(self):
        """Test liquidation statistics calculation"""
        stats = self.mock_moondev_api.get_liquidation_stats(hours=1)
        self.assertIsNotNone(stats)
        self.assertIn('total_liquidations', stats)
        self.assertIn('total_amount', stats)
        self.assertIn('long_liquidations', stats)
        self.assertIn('short_liquidations', stats)
        self.assertIn('long_amount', stats)
        self.assertIn('short_amount', stats)
    
    def test_position_tracking_creation(self):
        """Test position tracking DataFrame creation"""
        from mm_02_aster import create_empty_positions_df
        
        df = create_empty_positions_df()
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 0)
        
        expected_columns = [
            'position_id', 'symbol', 'side', 'entry_time', 'exit_time',
            'entry_price', 'exit_price', 'size', 'leverage', 'entry_value_usd',
            'exit_value_usd', 'pnl_percent', 'pnl_usd', 'time_in_position_min',
            'ppm', 'is_active'
        ]
        
        for col in expected_columns:
            self.assertIn(col, df.columns)
    
    def test_should_enter_trade_logic(self):
        """Test trade entry decision logic"""
        from mm_02_aster import should_enter_trade
        
        # Test with no trading bias
        should_enter, message = should_enter_trade(10000, 5000)
        self.assertFalse(should_enter)
        self.assertIn("No trading bias", message)
        
        # Test with long bias and sufficient liquidations
        with patch('mm_02_aster.trading_bias', 'long'):
            should_enter, message = should_enter_trade(15000, 5000)
            self.assertTrue(should_enter)
            self.assertIn("ENTER LONG", message)
        
        # Test with short bias and sufficient liquidations
        with patch('mm_02_aster.trading_bias', 'short'):
            should_enter, message = should_enter_trade(5000, 15000)
            self.assertTrue(should_enter)
            self.assertIn("ENTER SHORT", message)
    
    def test_ppm_calculation(self):
        """Test Profit Per Minute calculation"""
        from mm_02_aster import ppm_close
        
        # Mock position data
        mock_position = {
            'position_id': 'test_123',
            'entry_time': datetime.now() - timedelta(minutes=10),
            'entry_value_usd': 1000
        }
        
        # Mock get_active_position to return our test position
        with patch('mm_02_aster.get_active_position', return_value=mock_position):
            with patch('mm_02_aster.quiet_get_position', return_value=([], True, 0.1, 'SOLUSDT', 100.0, 2.0, True)):
                with patch('mm_02_aster.funcs.kill_switch'):
                    with patch('mm_02_aster.record_position_exit'):
                        result = ppm_close('SOLUSDT', 0.2, -1.0, 1, 120000)
                        # Should return False since we're not hitting any exit conditions
                        self.assertIsInstance(result, bool)

class TestIntegration(unittest.TestCase):
    """Integration tests for the complete bot workflow"""
    
    def setUp(self):
        """Set up integration test fixtures"""
        self.mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
        self.mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
    
    @patch('mm_02_aster.api', MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET))
    @patch('mm_02_aster.moondev_api', MockMoonDevAPI(TEST_MOONDEV_API_KEY))
    def test_market_analysis_workflow(self):
        """Test the complete market analysis workflow"""
        from mm_02_aster import analyze_market
        
        # This should run without errors
        result = analyze_market()
        self.assertIsInstance(result, bool)
    
    @patch('mm_02_aster.api', MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET))
    @patch('mm_02_aster.moondev_api', MockMoonDevAPI(TEST_MOONDEV_API_KEY))
    def test_liquidation_detection_workflow(self):
        """Test the liquidation detection workflow"""
        from mm_02_aster import get_recent_liquidations
        
        # This should return mock liquidation data
        liquidations, long_amt, short_amt = get_recent_liquidations()
        self.assertIsInstance(long_amt, (int, float))
        self.assertIsInstance(short_amt, (int, float))

if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)
