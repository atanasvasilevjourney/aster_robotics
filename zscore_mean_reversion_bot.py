"""
Z-Score Mean Reversion Bot for Aster Exchange
Based on Pine Script strategy with enhanced features for airdrop farming
"""

import sys
import os
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import traceback
from termcolor import colored
import colorama
from colorama import Fore, Back, Style
from dotenv import load_dotenv
import schedule
from aster_api import AsterAPI
from aster_funcs import AsterFuncs
from api import MoonDevAPI

# Initialize colorama
colorama.init(autoreset=True)

# Load environment variables
load_dotenv()

# Get API keys
ASTER_API_KEY = os.getenv('ASTER_API_KEY')
ASTER_API_SECRET = os.getenv('ASTER_API_SECRET')
MOONDEV_API_KEY = os.getenv('MOONDEV_API_KEY')

# ===== CONFIGURATION =====
# Trading Parameters
SYMBOL = 'SOLUSDT'  # Default symbol
LEVERAGE = 30  # High leverage for volume farming
POSITION_SIZE_PCT = 95  # Percentage of account equity to use

# Z-Score Parameters
LOOKBACK_PERIOD = 20  # Rolling window for Z-Score calculation
ENTRY_THRESHOLD = 2.0  # Z-Score threshold for entry
EXIT_THRESHOLD = 0.5  # Z-Score threshold for exit
PRICE_SOURCE = 'close'  # Price source for calculation

# Risk Management
STOP_LOSS_PCT = 3.0  # Stop loss percentage
MAX_POSITIONS = 1  # Maximum concurrent positions
TAKE_PROFIT_PCT = 2.0  # Take profit percentage

# Volume Farming Settings
MIN_VOLUME_PER_DAY = 1000000  # Minimum volume target per day (USD)
MAX_TRADES_PER_HOUR = 10  # Maximum trades per hour
VOLUME_TARGET_MULTIPLIER = 1.5  # Target 1.5x minimum volume

# API Initialization
api = AsterAPI(ASTER_API_KEY, ASTER_API_SECRET)
funcs = AsterFuncs(api)
moondev_api = MoonDevAPI(api_key=MOONDEV_API_KEY)

class ZScoreMeanReversionBot:
    def __init__(self):
        self.symbol = SYMBOL
        self.leverage = LEVERAGE
        self.position_size_pct = POSITION_SIZE_PCT
        self.lookback_period = LOOKBACK_PERIOD
        self.entry_threshold = ENTRY_THRESHOLD
        self.exit_threshold = EXIT_THRESHOLD
        self.stop_loss_pct = STOP_LOSS_PCT
        self.take_profit_pct = TAKE_PROFIT_PCT
        self.max_positions = MAX_POSITIONS
        
        # State tracking
        self.current_position = None
        self.position_entry_time = None
        self.position_entry_price = None
        self.position_side = None
        self.daily_volume = 0
        self.daily_trades = 0
        self.last_trade_time = None
        
        # Price history for Z-Score calculation
        self.price_history = []
        self.max_history = 100  # Keep last 100 prices
        
        print(f"{Fore.CYAN}🚀 Z-Score Mean Reversion Bot Initialized")
        print(f"{Fore.YELLOW}📊 Symbol: {self.symbol}")
        print(f"{Fore.YELLOW}⚖️ Leverage: {self.leverage}x")
        print(f"{Fore.YELLOW}📈 Position Size: {self.position_size_pct}%")
        print(f"{Fore.YELLOW}🎯 Entry Threshold: {self.entry_threshold}")
        print(f"{Fore.YELLOW}🎯 Exit Threshold: {self.exit_threshold}")
    
    def calculate_zscore(self, prices):
        """Calculate Z-Score for the given price series"""
        if len(prices) < self.lookback_period:
            return None
        
        # Use the last lookback_period prices
        recent_prices = prices[-self.lookback_period:]
        
        # Calculate rolling mean and standard deviation
        rolling_mean = np.mean(recent_prices)
        rolling_std = np.std(recent_prices)
        
        if rolling_std == 0:
            return 0
        
        # Calculate Z-Score for the current price
        current_price = recent_prices[-1]
        zscore = (current_price - rolling_mean) / rolling_std
        
        return zscore
    
    def get_current_price(self):
        """Get current price for the symbol"""
        try:
            ticker = api.get_ticker_24hr(self.symbol)
            return float(ticker['lastPrice'])
        except Exception as e:
            print(f"{Fore.RED}❌ Error getting price: {e}")
            return None
    
    def get_account_balance(self):
        """Get account balance for position sizing"""
        try:
            account = api.get_account_info()
            return float(account.get('availableBalance', 0))
        except Exception as e:
            print(f"{Fore.RED}❌ Error getting balance: {e}")
            return 0
    
    def calculate_position_size(self, price):
        """Calculate position size based on account balance and leverage"""
        balance = self.get_account_balance()
        if balance <= 0:
            return 0
        
        # Calculate position size as percentage of balance
        position_value = balance * (self.position_size_pct / 100)
        position_size = position_value / price
        
        return position_size
    
    def check_entry_conditions(self, zscore):
        """Check if entry conditions are met"""
        if zscore is None:
            return None
        
        # Long entry: Z-Score below negative threshold (oversold)
        if zscore < -self.entry_threshold:
            return 'long'
        
        # Short entry: Z-Score above positive threshold (overbought)
        if zscore > self.entry_threshold:
            return 'short'
        
        return None
    
    def check_exit_conditions(self, zscore):
        """Check if exit conditions are met"""
        if zscore is None or self.current_position is None:
            return False
        
        # Exit when Z-Score returns to neutral zone
        if abs(zscore) < self.exit_threshold:
            return True
        
        return False
    
    def place_order(self, side, size, price):
        """Place an order on the exchange"""
        try:
            # Adjust leverage first
            funcs.adjust_leverage_usd_size(self.symbol, size * price, self.leverage)
            
            # Place market order for immediate execution
            order_result = funcs.market_order(self.symbol, side, size)
            
            if order_result:
                print(f"{Fore.GREEN}✅ {side.upper()} order placed: {size} {self.symbol}")
                return True
            else:
                print(f"{Fore.RED}❌ Failed to place {side} order")
                return False
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error placing order: {e}")
            return False
    
    def close_position(self):
        """Close the current position"""
        if self.current_position is None:
            return False
        
        try:
            # Get current position info
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = funcs.get_position(self.symbol)
            
            if not in_pos:
                print(f"{Fore.YELLOW}⚠️ No position to close")
                self.current_position = None
                return True
            
            # Determine close side
            close_side = 'SELL' if is_long else 'BUY'
            close_size = abs(size)
            
            # Place closing order
            success = funcs.market_order(self.symbol, close_side, close_size)
            
            if success:
                print(f"{Fore.GREEN}✅ Position closed: {close_side} {close_size}")
                self.current_position = None
                self.position_entry_time = None
                self.position_entry_price = None
                self.position_side = None
                return True
            else:
                print(f"{Fore.RED}❌ Failed to close position")
                return False
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error closing position: {e}")
            return False
    
    def check_risk_management(self, current_price):
        """Check risk management conditions"""
        if self.current_position is None:
            return False
        
        try:
            # Get current position info
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = funcs.get_position(self.symbol)
            
            if not in_pos:
                return False
            
            # Check stop loss
            if pnl_perc <= -self.stop_loss_pct:
                print(f"{Fore.RED}🛑 Stop loss triggered: {pnl_perc:.2f}%")
                return True
            
            # Check take profit
            if pnl_perc >= self.take_profit_pct:
                print(f"{Fore.GREEN}🎯 Take profit triggered: {pnl_perc:.2f}%")
                return True
            
            return False
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error checking risk management: {e}")
            return False
    
    def update_volume_tracking(self, trade_value):
        """Update daily volume tracking"""
        self.daily_volume += trade_value
        self.daily_trades += 1
        self.last_trade_time = datetime.now()
    
    def should_trade(self):
        """Check if we should place a trade based on volume limits"""
        current_time = datetime.now()
        
        # Check daily volume target
        if self.daily_volume >= MIN_VOLUME_PER_DAY * VOLUME_TARGET_MULTIPLIER:
            print(f"{Fore.YELLOW}📊 Daily volume target reached: ${self.daily_volume:,.2f}")
            return False
        
        # Check hourly trade limit
        if self.last_trade_time:
            time_since_last = (current_time - self.last_trade_time).total_seconds() / 3600
            if time_since_last < (1 / MAX_TRADES_PER_HOUR):
                return False
        
        return True
    
    def run_bot_cycle(self):
        """Run one cycle of the bot"""
        try:
            print(f"\n{Fore.CYAN}{'='*60}")
            print(f"{Fore.CYAN}🔄 Z-Score Mean Reversion Bot Cycle")
            print(f"{Fore.CYAN}{'='*60}")
            print(f"{Fore.YELLOW}⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Get current price
            current_price = self.get_current_price()
            if current_price is None:
                print(f"{Fore.RED}❌ Failed to get current price")
                return
            
            print(f"{Fore.CYAN}💰 Current Price: ${current_price:.4f}")
            
            # Add to price history
            self.price_history.append(current_price)
            if len(self.price_history) > self.max_history:
                self.price_history.pop(0)
            
            # Calculate Z-Score
            zscore = self.calculate_zscore(self.price_history)
            if zscore is not None:
                print(f"{Fore.CYAN}📊 Z-Score: {zscore:.3f}")
            
            # Check if we have a position
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = funcs.get_position(self.symbol)
            
            if in_pos:
                print(f"{Fore.GREEN}📈 In Position: {size} {self.symbol} | PnL: {pnl_perc:.2f}%")
                
                # Check risk management
                if self.check_risk_management(current_price):
                    self.close_position()
                    return
                
                # Check Z-Score exit conditions
                if self.check_exit_conditions(zscore):
                    print(f"{Fore.YELLOW}🎯 Z-Score exit condition met")
                    self.close_position()
                    return
                
                print(f"{Fore.YELLOW}⏳ Holding position...")
                
            else:
                print(f"{Fore.YELLOW}🔍 No position, looking for entry...")
                
                # Check if we should trade
                if not self.should_trade():
                    print(f"{Fore.YELLOW}⏸️ Volume limits reached, skipping trade")
                    return
                
                # Check entry conditions
                entry_side = self.check_entry_conditions(zscore)
                if entry_side:
                    print(f"{Fore.GREEN}🎯 Entry signal: {entry_side.upper()}")
                    
                    # Calculate position size
                    position_size = self.calculate_position_size(current_price)
                    if position_size <= 0:
                        print(f"{Fore.RED}❌ Invalid position size")
                        return
                    
                    # Place order
                    order_side = 'BUY' if entry_side == 'long' else 'SELL'
                    success = self.place_order(order_side, position_size, current_price)
                    
                    if success:
                        self.current_position = entry_side
                        self.position_entry_time = datetime.now()
                        self.position_entry_price = current_price
                        self.position_side = entry_side
                        
                        # Update volume tracking
                        trade_value = position_size * current_price
                        self.update_volume_tracking(trade_value)
                        
                        print(f"{Fore.GREEN}✅ Position opened: {entry_side.upper()}")
                    else:
                        print(f"{Fore.RED}❌ Failed to open position")
                else:
                    print(f"{Fore.YELLOW}⏳ No entry signal (Z-Score: {zscore:.3f})")
            
            # Display daily stats
            print(f"\n{Fore.CYAN}📊 Daily Stats:")
            print(f"{Fore.CYAN}💰 Volume: ${self.daily_volume:,.2f}")
            print(f"{Fore.CYAN}📈 Trades: {self.daily_trades}")
            print(f"{Fore.CYAN}🎯 Target: ${MIN_VOLUME_PER_DAY:,.2f}")
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in bot cycle: {e}")
            print(f"{Fore.RED}🟥 Stack trace:\n{traceback.format_exc()}")

def main():
    """Main function to run the bot"""
    print(f"{Fore.CYAN}🚀 Starting Z-Score Mean Reversion Bot")
    print(f"{Fore.CYAN}{'='*60}")
    
    # Create bot instance
    bot = ZScoreMeanReversionBot()
    
    # Run initial cycle
    bot.run_bot_cycle()
    
    # Schedule bot to run every minute
    schedule.every(1).minutes.do(bot.run_bot_cycle)
    
    print(f"{Fore.GREEN}✅ Bot scheduled to run every minute")
    print(f"{Fore.GREEN}🎯 Target: ${MIN_VOLUME_PER_DAY:,.2f} daily volume")
    
    # Main loop
    while True:
        try:
            schedule.run_pending()
            time.sleep(1)
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}⏹️ Bot stopped by user")
            break
        except Exception as e:
            print(f"{Fore.RED}❌ Error in main loop: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()
