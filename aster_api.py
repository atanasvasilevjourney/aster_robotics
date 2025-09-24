"""
Aster Exchange API Wrapper
Handles all API communication with Aster Exchange
"""

import requests
import hmac
import hashlib
import time
import json
from urllib.parse import urlencode

class AsterAPI:
    def __init__(self, api_key, api_secret, base_url="https://api.aster.exchange"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url
        self.session = requests.Session()
    
    def _generate_signature(self, query_string):
        """Generate HMAC SHA256 signature for API requests"""
        return hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _make_request(self, method, endpoint, params=None, signed=False):
        """Make HTTP request to Aster Exchange API"""
        url = f"{self.base_url}{endpoint}"
        
        if params is None:
            params = {}
        
        if signed:
            params['timestamp'] = int(time.time() * 1000)
            query_string = urlencode(params)
            params['signature'] = self._generate_signature(query_string)
            params['apiKey'] = self.api_key
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, params=params)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=params)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url, params=params)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.RequestException as e:
            print(f"API request failed: {e}")
            return None
    
    def get_ticker_24hr(self, symbol):
        """Get 24hr ticker statistics for a symbol"""
        return self._make_request('GET', '/api/v3/ticker/24hr', {'symbol': symbol})
    
    def get_orderbook(self, symbol, limit=100):
        """Get order book for a symbol"""
        return self._make_request('GET', '/api/v3/depth', {'symbol': symbol, 'limit': limit})
    
    def get_account_info(self):
        """Get account information"""
        return self._make_request('GET', '/api/v3/account', signed=True)
    
    def get_open_orders(self, symbol=None):
        """Get open orders for a symbol or all symbols"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        return self._make_request('GET', '/api/v3/openOrders', params, signed=True)
    
    def place_order(self, symbol, side, order_type, quantity, price=None, time_in_force='GTC'):
        """Place a new order"""
        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
            'timeInForce': time_in_force
        }
        
        if price:
            params['price'] = price
        
        return self._make_request('POST', '/api/v3/order', params, signed=True)
    
    def cancel_order(self, symbol, order_id=None, orig_client_order_id=None):
        """Cancel an order"""
        params = {'symbol': symbol}
        if order_id:
            params['orderId'] = order_id
        elif orig_client_order_id:
            params['origClientOrderId'] = orig_client_order_id
        
        return self._make_request('DELETE', '/api/v3/order', params, signed=True)
    
    def cancel_all_orders(self, symbol):
        """Cancel all open orders for a symbol"""
        return self._make_request('DELETE', '/api/v3/openOrders', {'symbol': symbol}, signed=True)
    
    def get_position_info(self, symbol=None):
        """Get position information"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        return self._make_request('GET', '/api/v3/positionRisk', params, signed=True)
