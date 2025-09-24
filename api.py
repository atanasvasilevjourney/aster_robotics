"""
MoonDevAPI for real liquidation data
Provides access to liquidation data from Moon Dev API
"""

import requests
import pandas as pd
from datetime import datetime, timedelta

class MoonDevAPI:
    def __init__(self, api_key, base_url="https://api.moondev.io"):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        })
    
    def get_liquidation_data(self, limit=1000, symbol=None, start_time=None, end_time=None):
        """
        Get liquidation data from Moon Dev API
        
        Args:
            limit: Maximum number of records to return
            symbol: Filter by specific symbol (optional)
            start_time: Start time for data range (optional)
            end_time: End time for data range (optional)
        
        Returns:
            pandas.DataFrame: Liquidation data or None if error
        """
        try:
            params = {'limit': limit}
            
            if symbol:
                params['symbol'] = symbol
            if start_time:
                params['start_time'] = start_time
            if end_time:
                params['end_time'] = end_time
            
            response = self.session.get(f"{self.base_url}/liquidations", params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if 'data' in data and data['data']:
                # Convert to DataFrame
                df = pd.DataFrame(data['data'])
                return df
            else:
                print("No liquidation data available")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching liquidation data: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error: {e}")
            return None
    
    def get_recent_liquidations(self, minutes=5, symbol=None):
        """
        Get recent liquidations within specified time window
        
        Args:
            minutes: Time window in minutes
            symbol: Filter by specific symbol (optional)
        
        Returns:
            pandas.DataFrame: Recent liquidation data
        """
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(minutes=minutes)
            
            return self.get_liquidation_data(
                limit=1000,
                symbol=symbol,
                start_time=int(start_time.timestamp() * 1000),
                end_time=int(end_time.timestamp() * 1000)
            )
        except Exception as e:
            print(f"Error getting recent liquidations: {e}")
            return None
    
    def get_liquidation_stats(self, symbol=None, hours=24):
        """
        Get liquidation statistics for a time period
        
        Args:
            symbol: Filter by specific symbol (optional)
            hours: Time period in hours
        
        Returns:
            dict: Statistics including total liquidations, amounts, etc.
        """
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)
            
            df = self.get_liquidation_data(
                limit=10000,
                symbol=symbol,
                start_time=int(start_time.timestamp() * 1000),
                end_time=int(end_time.timestamp() * 1000)
            )
            
            if df is None or df.empty:
                return {
                    'total_liquidations': 0,
                    'total_amount': 0,
                    'long_liquidations': 0,
                    'short_liquidations': 0,
                    'long_amount': 0,
                    'short_amount': 0
                }
            
            # Calculate statistics
            total_liquidations = len(df)
            total_amount = df['amount'].sum() if 'amount' in df.columns else 0
            
            # Separate long and short liquidations
            long_liqs = df[df['side'] == 'SELL'] if 'side' in df.columns else pd.DataFrame()
            short_liqs = df[df['side'] == 'BUY'] if 'side' in df.columns else pd.DataFrame()
            
            long_liquidations = len(long_liqs)
            short_liquidations = len(short_liqs)
            long_amount = long_liqs['amount'].sum() if not long_liqs.empty and 'amount' in long_liqs.columns else 0
            short_amount = short_liqs['amount'].sum() if not short_liqs.empty and 'amount' in short_liqs.columns else 0
            
            return {
                'total_liquidations': total_liquidations,
                'total_amount': total_amount,
                'long_liquidations': long_liquidations,
                'short_liquidations': short_liquidations,
                'long_amount': long_amount,
                'short_amount': short_amount
            }
            
        except Exception as e:
            print(f"Error getting liquidation stats: {e}")
            return None
