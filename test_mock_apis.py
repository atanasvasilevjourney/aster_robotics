"""
Mock API implementations for testing
Simulates real API responses without making actual network calls
"""

import pandas as pd
from datetime import datetime, timedelta
import random
from test_config import *

class MockAsterAPI:
    """Mock implementation of AsterAPI for testing"""
    
    def __init__(self, api_key, api_secret, base_url="https://api.aster.exchange"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url
        self.orders = []  # Track orders for testing
        self.positions = MOCK_POSITION_DATA.copy()
    
    def get_ticker_24hr(self, symbol):
        """Mock ticker data with some randomness"""
        data = MOCK_TICKER_DATA.copy()
        # Add some randomness to simulate real market data
        base_price = float(data['lastPrice'])
        price_change = random.uniform(-5, 5)
        new_price = base_price * (1 + price_change / 100)
        data['lastPrice'] = str(round(new_price, 2))
        data['priceChangePercent'] = str(round(price_change, 2))
        return data
    
    def get_orderbook(self, symbol, limit=100):
        """Mock orderbook data"""
        return MOCK_ORDERBOOK_DATA.copy()
    
    def get_account_info(self):
        """Mock account information"""
        return MOCK_ACCOUNT_DATA.copy()
    
    def get_open_orders(self, symbol=None):
        """Mock open orders (empty for testing)"""
        return []
    
    def place_order(self, symbol, side, order_type, quantity, price=None, time_in_force='GTC'):
        """Mock order placement"""
        order_id = f"test_order_{len(self.orders) + 1}"
        order = {
            'orderId': order_id,
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
            'price': price,
            'status': 'NEW'
        }
        self.orders.append(order)
        return {'orderId': order_id, 'status': 'NEW'}
    
    def cancel_order(self, symbol, order_id=None, orig_client_order_id=None):
        """Mock order cancellation"""
        if order_id:
            for order in self.orders:
                if order['orderId'] == order_id:
                    order['status'] = 'CANCELED'
                    return {'orderId': order_id, 'status': 'CANCELED'}
        return {'status': 'CANCELED'}
    
    def cancel_all_orders(self, symbol):
        """Mock cancel all orders"""
        for order in self.orders:
            if order['symbol'] == symbol:
                order['status'] = 'CANCELED'
        return {'status': 'CANCELED'}
    
    def get_position_info(self, symbol=None):
        """Mock position information"""
        return self.positions

class MockMoonDevAPI:
    """Mock implementation of MoonDevAPI for testing"""
    
    def __init__(self, api_key, base_url="https://api.moondev.io"):
        self.api_key = api_key
        self.base_url = base_url
    
    def get_liquidation_data(self, limit=1000, symbol=None, start_time=None, end_time=None):
        """Mock liquidation data with realistic timestamps"""
        # Generate mock liquidations with recent timestamps
        now = datetime.now()
        liquidations = []
        
        for i in range(min(limit, 50)):  # Limit to 50 for testing
            # Random time within last 24 hours
            random_minutes = random.randint(0, 1440)
            timestamp = now - timedelta(minutes=random_minutes)
            
            liquidation = {
                'symbol': 'SOL',
                'side': random.choice(['SELL', 'BUY']),
                'amount': random.uniform(1000, 50000),
                'timestamp': str(int(timestamp.timestamp() * 1000)),
                'price': random.uniform(95, 105)
            }
            liquidations.append(liquidation)
        
        return pd.DataFrame(liquidations)
    
    def get_recent_liquidations(self, minutes=5, symbol=None):
        """Mock recent liquidations"""
        end_time = datetime.now()
        start_time = end_time - timedelta(minutes=minutes)
        
        return self.get_liquidation_data(
            limit=1000,
            symbol=symbol,
            start_time=int(start_time.timestamp() * 1000),
            end_time=int(end_time.timestamp() * 1000)
        )
    
    def get_liquidation_stats(self, symbol=None, hours=24):
        """Mock liquidation statistics"""
        df = self.get_recent_liquidations(minutes=hours*60, symbol=symbol)
        
        if df is None or df.empty:
            return {
                'total_liquidations': 0,
                'total_amount': 0,
                'long_liquidations': 0,
                'short_liquidations': 0,
                'long_amount': 0,
                'short_amount': 0
            }
        
        total_liquidations = len(df)
        total_amount = df['amount'].sum()
        
        long_liqs = df[df['side'] == 'SELL']
        short_liqs = df[df['side'] == 'BUY']
        
        return {
            'total_liquidations': total_liquidations,
            'total_amount': total_amount,
            'long_liquidations': len(long_liqs),
            'short_liquidations': len(short_liqs),
            'long_amount': long_liqs['amount'].sum() if not long_liqs.empty else 0,
            'short_amount': short_liqs['amount'].sum() if not short_liqs.empty else 0
        }
