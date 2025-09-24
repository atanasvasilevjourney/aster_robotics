"""
Volume Farming Bot for Aster Exchange
Designed to generate maximum volume for airdrop farming
Uses multiple strategies to maximize RH points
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
LEVERAGE = 50  # Maximum leverage for volume farming
POSITION_SIZE_PCT = 95  # Percentage of account equity to use

# Volume Farming Parameters
DAILY_VOLUME_TARGET = 5000000  # Target daily volume in USD
HOURLY_VOLUME_TARGET = 200000  # Target hourly volume in USD
MIN_TRADE_INTERVAL = 30  # Minimum seconds between trades
MAX_TRADE_INTERVAL = 300  # Maximum seconds between trades

# Strategy Parameters
CONSECUTIVE_BARS_LOOKBACK = 3  # Lookback for consecutive bar strategy
PRICE_MOMENTUM_LOOKBACK = 5  # Lookback for price momentum
VOLATILITY_THRESHOLD = 0.5  # Volatility threshold for trading

# Risk Management
MAX_LOSS_PER_TRADE = 2.0  # Maximum loss per trade (%)
MAX_DAILY_LOSS = 10.0  # Maximum daily loss (%)
EMERGENCY_STOP_LOSS = 5.0  # Emergency stop loss (%)

# API Initialization
api = AsterAPI(ASTER_API_KEY, ASTER_API_SECRET)
funcs = AsterFuncs(api)
moondev_api = MoonDevAPI(api_key=MOONDEV_API_KEY)

class VolumeFarmingBot:
    def __init__(self):
        self.symbol = SYMBOL
        self.leverage = LEVERAGE
        self.position_size_pct = POSITION_SIZE_PCT
        
        # Volume tracking
        self.daily_volume = 0
        self.hourly_volume = 0
        self.daily_trades = 0
        self.hourly_trades = 0
        self.daily_pnl = 0
        self.start_time = datetime.now()
        
        # Price history
        self.price_history = []
        self.max_history = 100
        
        # Strategy state
        self.current_strategy = None
        self.last_trade_time = None
        self.consecutive_direction = 0
        self.momentum_score = 0
        
        print(f"{Fore.CYAN}🚀 Volume Farming Bot Initialized")
        print(f"{Fore.YELLOW}📊 Symbol: {self.symbol}")
        print(f"{Fore.YELLOW}⚖️ Leverage: {self.leverage}x")
        print(f"{Fore.YELLOW}📈 Position Size: {self.position_size_pct}%")
        print(f"{Fore.YELLOW}🎯 Daily Target: ${DAILY_VOLUME_TARGET:,.2f}")
        print(f"{Fore.YELLOW}🎯 Hourly Target: ${HOURLY_VOLUME_TARGET:,.2f}")
    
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
    
    def calculate_consecutive_bars(self):
        """Calculate consecutive bar direction"""
        if len(self.price_history) < CONSECUTIVE_BARS_LOOKBACK + 1:
            return 0
        
        recent_prices = self.price_history[-CONSECUTIVE_BARS_LOOKBACK-1:]
        consecutive_up = 0
        consecutive_down = 0
        
        for i in range(1, len(recent_prices)):
            if recent_prices[i] > recent_prices[i-1]:
                consecutive_up += 1
                consecutive_down = 0
            elif recent_prices[i] < recent_prices[i-1]:
                consecutive_down += 1
                consecutive_up = 0
            else:
                consecutive_up = 0
                consecutive_down = 0
        
        if consecutive_up >= CONSECUTIVE_BARS_LOOKBACK:
            return 1  # Strong uptrend
        elif consecutive_down >= CONSECUTIVE_BARS_LOOKBACK:
            return -1  # Strong downtrend
        else:
            return 0  # No clear trend
    
    def calculate_momentum_score(self):
        """Calculate price momentum score"""
        if len(self.price_history) < PRICE_MOMENTUM_LOOKBACK + 1:
            return 0
        
        recent_prices = self.price_history[-PRICE_MOMENTUM_LOOKBACK-1:]
        momentum = 0
        
        for i in range(1, len(recent_prices)):
            if recent_prices[i] > recent_prices[i-1]:
                momentum += 1
            elif recent_prices[i] < recent_prices[i-1]:
                momentum -= 1
        
        return momentum / PRICE_MOMENTUM_LOOKBACK
    
    def calculate_volatility(self):
        """Calculate price volatility"""
        if len(self.price_history) < 10:
            return 0
        
        recent_prices = self.price_history[-10:]
        returns = []
        
        for i in range(1, len(recent_prices)):
            ret = (recent_prices[i] - recent_prices[i-1]) / recent_prices[i-1]
            returns.append(ret)
        
        return np.std(returns)
    
    def select_strategy(self):
        """Select trading strategy based on market conditions"""
        strategies = [
            'consecutive_bars',
            'momentum_reversal',
            'volatility_breakout',
            'random_direction'
        ]
        
        # Weight strategies based on market conditions
        volatility = self.calculate_volatility()
        momentum = self.calculate_momentum_score()
        
        if volatility > VOLATILITY_THRESHOLD:
            # High volatility - prefer breakout strategies
            return random.choice(['volatility_breakout', 'momentum_reversal'])
        elif abs(momentum) > 0.6:
            # Strong momentum - follow the trend
            return 'momentum_reversal'
        else:
            # Normal conditions - use all strategies
            return random.choice(strategies)
    
    def get_trade_signal(self, strategy):
        """Get trade signal based on selected strategy"""
        if strategy == 'consecutive_bars':
            consecutive = self.calculate_consecutive_bars()
            if consecutive == 1:
                return 'short'  # Sell after consecutive up bars
            elif consecutive == -1:
                return 'long'  # Buy after consecutive down bars
            else:
                return None
        
        elif strategy == 'momentum_reversal':
            momentum = self.calculate_momentum_score()
            if momentum > 0.6:
                return 'short'  # Sell on strong upward momentum
            elif momentum < -0.6:
                return 'long'  # Buy on strong downward momentum
            else:
                return None
        
        elif strategy == 'volatility_breakout':
            volatility = self.calculate_volatility()
            if volatility > VOLATILITY_THRESHOLD:
                # Random direction on high volatility
                return random.choice(['long', 'short'])
            else:
                return None
        
        elif strategy == 'random_direction':
            # Pure random for maximum volume
            return random.choice(['long', 'short'])
        
        return None
    
    def should_trade(self):
        """Check if we should place a trade"""
        current_time = datetime.now()
        
        # Check if we've reached daily targets
        if self.daily_volume >= DAILY_VOLUME_TARGET:
            return False
        
        # Check if we've reached hourly targets
        if self.hourly_volume >= HOURLY_VOLUME_TARGET:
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
    
    def place_trade(self, side, size, price):
        """Place a trade on the exchange"""
        try:
            # Adjust leverage
            funcs.adjust_leverage_usd_size(self.symbol, size * price, self.leverage)
            
            # Place market order
            order_side = 'BUY' if side == 'long' else 'SELL'
            success = funcs.market_order(self.symbol, order_side, size)
            
            if success:
                # Update volume tracking
                trade_value = size * price
                self.daily_volume += trade_value
                self.hourly_volume += trade_value
                self.daily_trades += 1
                self.hourly_trades += 1
                self.last_trade_time = datetime.now()
                
                print(f"{Fore.GREEN}✅ {side.upper()} trade placed: {size} {self.symbol}")
                print(f"{Fore.CYAN}💰 Trade Value: ${trade_value:,.2f}")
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
                if pnl_perc <= -MAX_LOSS_PER_TRADE:
                    print(f"{Fore.RED}🛑 Stop loss triggered: {pnl_perc:.2f}%")
                    self.close_position()
                    return True
            
            return False
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error checking risk management: {e}")
            return False
    
    def reset_hourly_stats(self):
        """Reset hourly statistics"""
        self.hourly_volume = 0
        self.hourly_trades = 0
    
    def run_bot_cycle(self):
        """Run one cycle of the bot"""
        try:
            print(f"\n{Fore.CYAN}{'='*60}")
            print(f"{Fore.CYAN}🔄 Volume Farming Bot Cycle")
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
            print(f"{Fore.CYAN}🎯 Strategy: {strategy}")
            
            # Get trade signal
            signal = self.get_trade_signal(strategy)
            if signal:
                print(f"{Fore.GREEN}🎯 Trade Signal: {signal.upper()}")
                
                # Calculate position size
                position_size = self.calculate_position_size(current_price)
                if position_size <= 0:
                    print(f"{Fore.RED}❌ Invalid position size")
                    return
                
                # Place trade
                success = self.place_trade(signal, position_size, current_price)
                
                if success:
                    self.current_strategy = strategy
                    print(f"{Fore.GREEN}✅ Trade executed successfully")
                else:
                    print(f"{Fore.RED}❌ Trade execution failed")
            else:
                print(f"{Fore.YELLOW}⏳ No trade signal")
            
            # Display statistics
            print(f"\n{Fore.CYAN}📊 Volume Statistics:")
            print(f"{Fore.CYAN}💰 Daily Volume: ${self.daily_volume:,.2f} / ${DAILY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}💰 Hourly Volume: ${self.hourly_volume:,.2f} / ${HOURLY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}📈 Daily Trades: {self.daily_trades}")
            print(f"{Fore.CYAN}📈 Hourly Trades: {self.hourly_trades}")
            print(f"{Fore.CYAN}📊 Daily PnL: {self.daily_pnl:.2f}%")
            
            # Progress indicators
            daily_progress = (self.daily_volume / DAILY_VOLUME_TARGET) * 100
            hourly_progress = (self.hourly_volume / HOURLY_VOLUME_TARGET) * 100
            
            print(f"{Fore.CYAN}📊 Daily Progress: {daily_progress:.1f}%")
            print(f"{Fore.CYAN}📊 Hourly Progress: {hourly_progress:.1f}%")
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in bot cycle: {e}")
            print(f"{Fore.RED}🟥 Stack trace:\n{traceback.format_exc()}")

def main():
    """Main function to run the bot"""
    print(f"{Fore.CYAN}🚀 Starting Volume Farming Bot")
    print(f"{Fore.CYAN}{'='*60}")
    
    # Create bot instance
    bot = VolumeFarmingBot()
    
    # Run initial cycle
    bot.run_bot_cycle()
    
    # Schedule bot to run every 30 seconds for high frequency
    schedule.every(30).seconds.do(bot.run_bot_cycle)
    
    # Schedule hourly reset
    schedule.every().hour.do(bot.reset_hourly_stats)
    
    print(f"{Fore.GREEN}✅ Bot scheduled to run every 30 seconds")
    print(f"{Fore.GREEN}🎯 Daily Target: ${DAILY_VOLUME_TARGET:,.2f}")
    print(f"{Fore.GREEN}🎯 Hourly Target: ${HOURLY_VOLUME_TARGET:,.2f}")
    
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
