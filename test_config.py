"""
Test Configuration for Aster Trading Bot
Contains test settings and mock data
"""

# Test API Keys (these are fake - replace with your actual test keys)
TEST_ASTER_API_KEY = "test_aster_api_key_12345"
TEST_ASTER_API_SECRET = "test_aster_api_secret_67890"
TEST_MOONDEV_API_KEY = "test_moondev_api_key_abcdef"

# Test Configuration
TEST_SYMBOL = 'SOLUSDT'
TEST_LEVERAGE = 2  # Lower leverage for testing
TEST_POSITION_SIZE_USD = 5  # Smaller position size for testing
TEST_LIQUIDATION_TRIGGER_AMOUNT = 5  # Lower threshold for testing

# Test Data Directory
TEST_DATA_DIR = "test_data"
TEST_POSITIONS_FILE = f"{TEST_DATA_DIR}/test_position_history.csv"

# Mock Market Data
MOCK_TICKER_DATA = {
    'lastPrice': '100.50',
    'priceChangePercent': '2.5',
    'volume': '1000000'
}

MOCK_ORDERBOOK_DATA = {
    'bids': [['100.49', '1000'], ['100.48', '2000'], ['100.47', '1500']],
    'asks': [['100.51', '800'], ['100.52', '1200'], ['100.53', '900']]
}

MOCK_ACCOUNT_DATA = {
    'availableBalance': '1000.00',
    'totalBalance': '1000.00'
}

MOCK_POSITION_DATA = [
    {
        'symbol': 'SOLUSDT',
        'positionAmt': '0.0',
        'entryPrice': '0.0',
        'unrealizedPnl': '0.0',
        'notional': '0.0'
    }
]

MOCK_LIQUIDATION_DATA = [
    {
        'symbol': 'SOL',
        'side': 'SELL',
        'amount': '15000.0',
        'timestamp': '1640995200000',
        'price': '100.0'
    },
    {
        'symbol': 'SOL', 
        'side': 'BUY',
        'amount': '8000.0',
        'timestamp': '1640995260000',
        'price': '99.5'
    }
]
