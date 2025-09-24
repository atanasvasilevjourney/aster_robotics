"""
Multi-Strategy Bot for Aster Exchange
Combines Z-Score Mean Reversion and Volume Farming strategies
Optimized for maximum RH points generation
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
import random
import threading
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
LEVERAGE = 30  # Leverage for trading
POSITION_SIZE_PCT = 90  # Percentage of account equity to use

# Strategy Weights (must sum to 1.0)
ZSCORE_WEIGHT = 0.4  # Z-Score mean reversion
VOLUME_WEIGHT = 0.6  # Volume farming

# Z-Score Parameters
LOOKBACK_PERIOD = 20
ENTRY_THRESHOLD = 2.0
EXIT_THRESHOLD = 0.5

# Volume Farming Parameters
DAILY_VOLUME_TARGET = 10000000  # Target daily volume in USD
MIN_TRADE_INTERVAL = 15  # Minimum seconds between trades
MAX_TRADE_INTERVAL = 120  # Maximum seconds between trades

# Risk Management
STOP_LOSS_PCT = 2.0
TAKE_PROFIT_PCT = 1.5
MAX_DAILY_LOSS = 5.0
EMERGENCY_STOP_LOSS = 8.0

# API Initialization
api = AsterAPI(ASTER_API_KEY, ASTER_API_SECRET)
funcs = AsterFuncs(api)
moondev_api = MoonDevAPI(api_key=MOONDEV_API_KEY)

class MultiStrategyBot:
    def __init__(self):
        self.symbol = SYMBOL
        self.leverage = LEVERAGE
        self.position_size_pct = POSITION_SIZE_PCT
        
        # Volume tracking
        self.daily_volume = 0
        self.daily_trades = 0
        self.daily_pnl = 0
        self.start_time = datetime.now()
        
        # Price history
        self.price_history = []
        self.max_history = 200
        
        # Strategy state
        self.current_position = None
        self.position_entry_time = None
        self.position_entry_price = None
        self.position_side = None
        self.last_trade_time = None
        
        # Strategy performance tracking
        self.zscore_trades = 0
        self.volume_trades = 0
        self.zscore_pnl = 0
        self.volume_pnl = 0
        
        print(f"{Fore.CYAN}🚀 Multi-Strategy Bot Initialized")
        print(f"{Fore.YELLOW}📊 Symbol: {self.symbol}")
        print(f"{Fore.YELLOW}⚖️ Leverage: {self.leverage}x")
        print(f"{Fore.YELLOW}📈 Position Size: {self.position_size_pct}%")
        print(f"{Fore.YELLOW}🎯 Daily Target: ${DAILY_VOLUME_TARGET:,.2f}")
        print(f"{Fore.YELLOW}📊 Z-Score Weight: {ZSCORE_WEIGHT}")
        print(f"{Fore.YELLOW}📊 Volume Weight: {VOLUME_WEIGHT}")
    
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
    
    def update_price_history(self, price):
        """Update price history for analysis"""
        self.price_history.append(price)
        if len(self.price_history) > self.max_history:
            self.price_history.pop(0)
    
    def calculate_zscore(self, prices):
        """Calculate Z-Score for the given price series"""
        if len(prices) < LOOKBACK_PERIOD:
            return None
        
        recent_prices = prices[-LOOKBACK_PERIOD:]
        rolling_mean = np.mean(recent_prices)
        rolling_std = np.std(recent_prices)
        
        if rolling_std == 0:
            return 0
        
        current_price = recent_prices[-1]
        zscore = (current_price - rolling_mean) / rolling_std
        
        return zscore
    
    def get_zscore_signal(self, zscore):
        """Get Z-Score based trading signal"""
        if zscore is None:
            return None
        
        # Long entry: Z-Score below negative threshold (oversold)
        if zscore < -ENTRY_THRESHOLD:
            return 'long'
        
        # Short entry: Z-Score above positive threshold (overbought)
        if zscore > ENTRY_THRESHOLD:
            return 'short'
        
        return None
    
    def get_volume_signal(self):
        """Get volume farming signal"""
        if len(self.price_history) < 5:
            return None
        
        # Simple momentum-based signal
        recent_prices = self.price_history[-5:]
        momentum = (recent_prices[-1] - recent_prices[0]) / recent_prices[0]
        
        # Random direction with slight bias
        if abs(momentum) > 0.01:  # 1% momentum
            return 'long' if momentum > 0 else 'short'
        else:
            return random.choice(['long', 'short'])
    
    def select_strategy(self):
        """Select which strategy to use based on weights"""
        rand = random.random()
        
        if rand < ZSCORE_WEIGHT:
            return 'zscore'
        else:
            return 'volume'
    
    def should_trade(self):
        """Check if we should place a trade"""
        current_time = datetime.now()
        
        # Check daily volume target
        if self.daily_volume >= DAILY_VOLUME_TARGET:
            return False
        
        # Check trade frequency
        if self.last_trade_time:
            time_since_last = (current_time - self.last_trade_time).total_seconds()
            if time_since_last < MIN_TRADE_INTERVAL:
                return False
        
        # Check daily loss limit
        if self.daily_pnl <= -MAX_DAILY_LOSS:
            return False
        
        return True
    
    def place_trade(self, side, size, price, strategy):
        """Place a trade on the exchange"""
        try:
            # Adjust leverage
            funcs.adjust_leverage_usd_size(self.symbol, size * price, self.leverage)
            
            # Place market order
            order_side = 'BUY' if side == 'long' else 'SELL'
            success = funcs.market_order(self.symbol, order_side, size)
            
            if success:
                # Update tracking
                trade_value = size * price
                self.daily_volume += trade_value
                self.daily_trades += 1
                self.last_trade_time = datetime.now()
                
                # Update strategy tracking
                if strategy == 'zscore':
                    self.zscore_trades += 1
                else:
                    self.volume_trades += 1
                
                print(f"{Fore.GREEN}✅ {side.upper()} trade placed: {size} {self.symbol}")
                print(f"{Fore.CYAN}💰 Trade Value: ${trade_value:,.2f}")
                print(f"{Fore.CYAN}🎯 Strategy: {strategy.upper()}")
                return True
            else:
                print(f"{Fore.RED}❌ Failed to place {side} trade")
                return False
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error placing trade: {e}")
            return False
    
    def close_position(self):
        """Close any open position"""
        try:
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = funcs.get_position(self.symbol)
            
            if in_pos:
                close_side = 'SELL' if is_long else 'BUY'
                close_size = abs(size)
                
                success = funcs.market_order(self.symbol, close_side, close_size)
                
                if success:
                    print(f"{Fore.GREEN}✅ Position closed: {close_side} {close_size}")
                    # Update PnL tracking
                    self.daily_pnl += pnl_perc
                    return True
                else:
                    print(f"{Fore.RED}❌ Failed to close position")
                    return False
            else:
                return True
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error closing position: {e}")
            return False
    
    def check_risk_management(self):
        """Check risk management conditions"""
        try:
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = funcs.get_position(self.symbol)
            
            if in_pos:
                # Check emergency stop loss
                if pnl_perc <= -EMERGENCY_STOP_LOSS:
                    print(f"{Fore.RED}🛑 Emergency stop loss triggered: {pnl_perc:.2f}%")
                    self.close_position()
                    return True
                
                # Check regular stop loss
                if pnl_perc <= -STOP_LOSS_PCT:
                    print(f"{Fore.RED}🛑 Stop loss triggered: {pnl_perc:.2f}%")
                    self.close_position()
                    return True
                
                # Check take profit
                if pnl_perc >= TAKE_PROFIT_PCT:
                    print(f"{Fore.GREEN}🎯 Take profit triggered: {pnl_perc:.2f}%")
                    self.close_position()
                    return True
            
            return False
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error checking risk management: {e}")
            return False
    
    def run_bot_cycle(self):
        """Run one cycle of the bot"""
        try:
            print(f"\n{Fore.CYAN}{'='*60}")
            print(f"{Fore.CYAN}🔄 Multi-Strategy Bot Cycle")
            print(f"{Fore.CYAN}{'='*60}")
            print(f"{Fore.YELLOW}⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Get current price
            current_price = self.get_current_price()
            if current_price is None:
                print(f"{Fore.RED}❌ Failed to get current price")
                return
            
            print(f"{Fore.CYAN}💰 Current Price: ${current_price:.4f}")
            
            # Update price history
            self.update_price_history(current_price)
            
            # Check risk management
            if self.check_risk_management():
                return
            
            # Check if we should trade
            if not self.should_trade():
                print(f"{Fore.YELLOW}⏸️ Trading limits reached or cooldown active")
                return
            
            # Select strategy
            strategy = self.select_strategy()
            print(f"{Fore.CYAN}🎯 Selected Strategy: {strategy.upper()}")
            
            # Get trade signal based on strategy
            signal = None
            if strategy == 'zscore':
                zscore = self.calculate_zscore(self.price_history)
                if zscore is not None:
                    print(f"{Fore.CYAN}📊 Z-Score: {zscore:.3f}")
                signal = self.get_zscore_signal(zscore)
            else:  # volume strategy
                signal = self.get_volume_signal()
            
            if signal:
                print(f"{Fore.GREEN}🎯 Trade Signal: {signal.upper()}")
                
                # Calculate position size
                position_size = self.calculate_position_size(current_price)
                if position_size <= 0:
                    print(f"{Fore.RED}❌ Invalid position size")
                    return
                
                # Place trade
                success = self.place_trade(signal, position_size, current_price, strategy)
                
                if success:
                    self.current_position = signal
                    self.position_entry_time = datetime.now()
                    self.position_entry_price = current_price
                    self.position_side = signal
                    print(f"{Fore.GREEN}✅ Trade executed successfully")
                else:
                    print(f"{Fore.RED}❌ Trade execution failed")
            else:
                print(f"{Fore.YELLOW}⏳ No trade signal")
            
            # Display statistics
            print(f"\n{Fore.CYAN}📊 Bot Statistics:")
            print(f"{Fore.CYAN}💰 Daily Volume: ${self.daily_volume:,.2f} / ${DAILY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}📈 Daily Trades: {self.daily_trades}")
            print(f"{Fore.CYAN}📊 Daily PnL: {self.daily_pnl:.2f}%")
            print(f"{Fore.CYAN}🎯 Z-Score Trades: {self.zscore_trades}")
            print(f"{Fore.CYAN}🎯 Volume Trades: {self.volume_trades}")
            
            # Progress indicators
            daily_progress = (self.daily_volume / DAILY_VOLUME_TARGET) * 100
            print(f"{Fore.CYAN}📊 Daily Progress: {daily_progress:.1f}%")
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in bot cycle: {e}")
            print(f"{Fore.RED}🟥 Stack trace:\n{traceback.format_exc()}")

def main():
    """Main function to run the bot"""
    print(f"{Fore.CYAN}🚀 Starting Multi-Strategy Bot")
    print(f"{Fore.CYAN}{'='*60}")
    
    # Create bot instance
    bot = MultiStrategyBot()
    
    # Run initial cycle
    bot.run_bot_cycle()
    
    # Schedule bot to run every 20 seconds for high frequency
    schedule.every(20).seconds.do(bot.run_bot_cycle)
    
    print(f"{Fore.GREEN}✅ Bot scheduled to run every 20 seconds")
    print(f"{Fore.GREEN}🎯 Daily Target: ${DAILY_VOLUME_TARGET:,.2f}")
    print(f"{Fore.GREEN}📊 Z-Score Weight: {ZSCORE_WEIGHT}")
    print(f"{Fore.GREEN}📊 Volume Weight: {VOLUME_WEIGHT}")
    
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
