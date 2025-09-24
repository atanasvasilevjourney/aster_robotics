"""
Aster Exchange Helper Functions
Contains utility functions for trading operations
"""

import time
from aster_api import AsterAPI

class AsterFuncs:
    def __init__(self, api: AsterAPI):
        self.api = api
    
    def ask_bid(self, symbol):
        """Get current ask, bid, and orderbook for a symbol"""
        try:
            orderbook = self.api.get_orderbook(symbol, limit=20)
            if orderbook and 'asks' in orderbook and 'bids' in orderbook:
                asks = orderbook['asks']
                bids = orderbook['bids']
                
                if asks and bids:
                    ask = float(asks[0][0])
                    bid = float(bids[0][0])
                    return ask, bid, orderbook
            
            return None, None, None
        except Exception as e:
            print(f"Error getting ask/bid for {symbol}: {e}")
            return None, None, None
    
    def get_position(self, symbol):
        """Get current position information for a symbol"""
        try:
            positions = self.api.get_position_info(symbol)
            if positions:
                for pos in positions:
                    if pos['symbol'] == symbol and float(pos['positionAmt']) != 0:
                        return (
                            positions,  # All positions
                            True,       # In position
                            float(pos['positionAmt']),  # Size
                            symbol,     # Symbol
                            float(pos['entryPrice']),   # Entry price
                            float(pos['unrealizedPnl']) / float(pos['notional']) * 100 if float(pos['notional']) != 0 else 0,  # PnL %
                            float(pos['positionAmt']) > 0  # Is long
                        )
            
            return [], False, 0, symbol, 0, 0, False
        except Exception as e:
            print(f"Error getting position for {symbol}: {e}")
            return [], False, 0, symbol, 0, 0, False
    
    def adjust_leverage_usd_size(self, symbol, usd_amount, leverage):
        """Adjust leverage and calculate position size in USD"""
        try:
            # Set leverage (this would need to be implemented in the API)
            # For now, we'll just return the leverage and calculate size
            ask, bid, _ = self.ask_bid(symbol)
            if ask and bid:
                avg_price = (ask + bid) / 2
                position_size = usd_amount / avg_price
                return leverage, position_size
            
            return leverage, usd_amount / 100  # Fallback
        except Exception as e:
            print(f"Error adjusting leverage for {symbol}: {e}")
            return leverage, usd_amount / 100
    
    def limit_order(self, symbol, side, quantity, price, reduce_only=False):
        """Place a limit order"""
        try:
            order_type = 'LIMIT'
            params = {
                'symbol': symbol,
                'side': side,
                'type': order_type,
                'quantity': quantity,
                'price': price,
                'timeInForce': 'GTC'
            }
            
            if reduce_only:
                params['reduceOnly'] = True
            
            return self.api.place_order(symbol, side, order_type, quantity, price)
        except Exception as e:
            print(f"Error placing limit order for {symbol}: {e}")
            return None
    
    def market_order(self, symbol, side, quantity, reduce_only=False):
        """Place a market order"""
        try:
            order_type = 'MARKET'
            params = {
                'symbol': symbol,
                'side': side,
                'type': order_type,
                'quantity': quantity
            }
            
            if reduce_only:
                params['reduceOnly'] = True
            
            return self.api.place_order(symbol, side, order_type, quantity)
        except Exception as e:
            print(f"Error placing market order for {symbol}: {e}")
            return None
    
    def cancel_all_orders(self, symbol):
        """Cancel all open orders for a symbol"""
        try:
            return self.api.cancel_all_orders(symbol)
        except Exception as e:
            print(f"Error canceling orders for {symbol}: {e}")
            return None
    
    def kill_switch(self, symbol):
        """Emergency close all positions for a symbol"""
        try:
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = self.get_position(symbol)
            
            if in_pos:
                side = 'SELL' if is_long else 'BUY'
                quantity = abs(size)
                
                print(f"Emergency closing {symbol} position: {side} {quantity}")
                result = self.market_order(symbol, side, quantity, reduce_only=True)
                
                if result:
                    print(f"Position closed successfully")
                    return True
                else:
                    print(f"Failed to close position")
                    return False
            else:
                print(f"No position to close for {symbol}")
                return True
        except Exception as e:
            print(f"Error in kill_switch for {symbol}: {e}")
            return False
    
    def pnl_close(self, symbol, take_profit_pct, stop_loss_pct):
        """Check and close position based on PnL thresholds"""
        try:
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = self.get_position(symbol)
            
            if not in_pos:
                return False
            
            print(f"Position PnL: {pnl_perc:.2f}% (TP: {take_profit_pct}%, SL: {stop_loss_pct}%)")
            
            # Check take profit
            if pnl_perc >= take_profit_pct:
                print(f"closing position WIN {pnl_perc:.2f}%")
                self.kill_switch(symbol)
                return True
            
            # Check stop loss
            if pnl_perc <= stop_loss_pct:
                print(f"closing position LOSS {pnl_perc:.2f}%")
                self.kill_switch(symbol)
                return True
            
            return False
        except Exception as e:
            print(f"Error in pnl_close for {symbol}: {e}")
            return False
