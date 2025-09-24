"""
Aster High-Frequency Volume Bot
Ultra-fast volume generation for maximum RH points
Based on the Base Chain volume generator concept
"""

import sys
import os
import time
import random
import threading
from datetime import datetime, timedelta
import traceback
from termcolor import colored
import colorama
from colorama import Fore, Back, Style
from dotenv import load_dotenv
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

# High-Frequency Parameters
TRADES_PER_SECOND = 2  # Maximum trades per second
BURST_DURATION = 30  # Seconds per burst
BURST_INTERVAL = 60  # Seconds between bursts
TRADE_SIZE_MULTIPLIER = 0.1  # Smaller trades for speed

# Volume Targets
DAILY_VOLUME_TARGET = 50000000  # Target daily volume in USD
HOURLY_VOLUME_TARGET = 5000000  # Target hourly volume in USD

# Risk Management
MAX_LOSS_PER_TRADE = 0.5  # Maximum loss per trade (%)
MAX_DAILY_LOSS = 3.0  # Maximum daily loss (%)
EMERGENCY_STOP_LOSS = 5.0  # Emergency stop loss (%)

# API Initialization
api = AsterAPI(ASTER_API_KEY, ASTER_API_SECRET)
funcs = AsterFuncs(api)
moondev_api = MoonDevAPI(api_key=MOONDEV_API_KEY)

class AsterHighFrequencyBot:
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
        
        # High-frequency tracking
        self.burst_count = 0
        self.trades_in_burst = 0
        self.last_burst_time = None
        self.is_bursting = False
        
        # Performance metrics
        self.successful_trades = 0
        self.failed_trades = 0
        self.total_volume_generated = 0
        
        # Threading
        self.trade_threads = []
        self.stop_trading = False
        
        print(f"{Fore.CYAN}🚀 Aster High-Frequency Volume Bot Initialized")
        print(f"{Fore.YELLOW}📊 Symbol: {self.symbol}")
        print(f"{Fore.YELLOW}⚖️ Leverage: {self.leverage}x")
        print(f"{Fore.YELLOW}📈 Position Size: {self.position_size_pct}%")
        print(f"{Fore.YELLOW}⚡ Trades per Second: {TRADES_PER_SECOND}")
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
    
    def calculate_trade_size(self, price):
        """Calculate small trade size for high frequency"""
        balance = self.get_account_balance()
        if balance <= 0:
            return 0
        
        # Small position size for high frequency
        base_value = balance * (self.position_size_pct / 100) * TRADE_SIZE_MULTIPLIER
        position_size = base_value / price
        
        return position_size
    
    def execute_rapid_trade(self, price):
        """Execute a rapid trade for volume generation"""
        try:
            # Random direction
            direction = random.choice(['BUY', 'SELL'])
            trade_size = self.calculate_trade_size(price)
            
            if trade_size <= 0:
                return False
            
            # Execute trade
            success = funcs.market_order(self.symbol, direction, trade_size)
            
            if success:
                trade_value = trade_size * price
                self.daily_volume += trade_value
                self.hourly_volume += trade_value
                self.daily_trades += 1
                self.hourly_trades += 1
                self.total_volume_generated += trade_value
                self.successful_trades += 1
                self.trades_in_burst += 1
                
                return True
            else:
                self.failed_trades += 1
                return False
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error in rapid trade: {e}")
            self.failed_trades += 1
            return False
    
    def execute_buy_sell_pair(self, price):
        """Execute a rapid buy-sell pair"""
        try:
            trade_size = self.calculate_trade_size(price)
            
            if trade_size <= 0:
                return False
            
            # Buy
            buy_success = funcs.market_order(self.symbol, 'BUY', trade_size)
            if buy_success:
                self.daily_volume += trade_size * price
                self.hourly_volume += trade_size * price
                self.daily_trades += 1
                self.hourly_trades += 1
                self.total_volume_generated += trade_size * price
                self.successful_trades += 1
                self.trades_in_burst += 1
            
            # Sell
            sell_success = funcs.market_order(self.symbol, 'SELL', trade_size)
            if sell_success:
                self.daily_volume += trade_size * price
                self.hourly_volume += trade_size * price
                self.daily_trades += 1
                self.hourly_trades += 1
                self.total_volume_generated += trade_size * price
                self.successful_trades += 1
                self.trades_in_burst += 1
            
            return buy_success and sell_success
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in buy-sell pair: {e}")
            self.failed_trades += 1
            return False
    
    def trading_worker(self, price):
        """Worker thread for high-frequency trading"""
        while not self.stop_trading and self.is_bursting:
            try:
                # Choose trade type
                if random.random() < 0.7:  # 70% buy-sell pairs
                    self.execute_buy_sell_pair(price)
                else:  # 30% random trades
                    self.execute_rapid_trade(price)
                
                # Wait between trades
                time.sleep(1.0 / TRADES_PER_SECOND)
                
            except Exception as e:
                print(f"{Fore.RED}❌ Error in trading worker: {e}")
                time.sleep(0.1)
    
    def start_trading_burst(self, price):
        """Start a high-frequency trading burst"""
        if self.is_bursting:
            return
        
        self.is_bursting = True
        self.trades_in_burst = 0
        self.burst_count += 1
        self.last_burst_time = datetime.now()
        
        print(f"{Fore.CYAN}⚡ Starting trading burst #{self.burst_count}")
        print(f"{Fore.CYAN}⏱️ Duration: {BURST_DURATION} seconds")
        print(f"{Fore.CYAN}🎯 Target: {TRADES_PER_SECOND * BURST_DURATION} trades")
        
        # Start trading threads
        for i in range(TRADES_PER_SECOND):
            thread = threading.Thread(target=self.trading_worker, args=(price,))
            thread.daemon = True
            thread.start()
            self.trade_threads.append(thread)
        
        # Wait for burst duration
        time.sleep(BURST_DURATION)
        
        # Stop trading
        self.stop_trading = True
        self.is_bursting = False
        
        # Wait for threads to finish
        for thread in self.trade_threads:
            thread.join(timeout=1)
        
        self.trade_threads.clear()
        self.stop_trading = False
        
        print(f"{Fore.GREEN}✅ Burst completed: {self.trades_in_burst} trades")
    
    def check_risk_management(self):
        """Check risk management conditions"""
        try:
            # Check daily loss limit
            if self.daily_pnl <= -MAX_DAILY_LOSS:
                print(f"{Fore.RED}🛑 Daily loss limit reached: {self.daily_pnl:.2f}%")
                return True
            
            # Check if we have any open positions
            positions, in_pos, size, sym, entry_price, pnl_perc, is_long = funcs.get_position(self.symbol)
            
            if in_pos:
                # Check emergency stop loss
                if pnl_perc <= -EMERGENCY_STOP_LOSS:
                    print(f"{Fore.RED}🛑 Emergency stop loss triggered: {pnl_perc:.2f}%")
                    funcs.kill_switch(self.symbol)
                    return True
                
                # Check regular stop loss
                if pnl_perc <= -MAX_LOSS_PER_TRADE:
                    print(f"{Fore.RED}🛑 Stop loss triggered: {pnl_perc:.2f}%")
                    funcs.kill_switch(self.symbol)
                    return True
                
                # Update daily PnL
                self.daily_pnl += pnl_perc
            
            return False
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error checking risk management: {e}")
            return False
    
    def should_start_burst(self):
        """Check if we should start a new burst"""
        current_time = datetime.now()
        
        # Check daily volume target
        if self.daily_volume >= DAILY_VOLUME_TARGET:
            return False
        
        # Check hourly volume target
        if self.hourly_volume >= HOURLY_VOLUME_TARGET:
            return False
        
        # Check burst interval
        if self.last_burst_time:
            time_since_last = (current_time - self.last_burst_time).total_seconds()
            if time_since_last < BURST_INTERVAL:
                return False
        
        # Check daily loss limit
        if self.daily_pnl <= -MAX_DAILY_LOSS:
            return False
        
        return True
    
    def reset_hourly_stats(self):
        """Reset hourly statistics"""
        self.hourly_volume = 0
        self.hourly_trades = 0
    
    def run_bot_cycle(self):
        """Run one cycle of the bot"""
        try:
            print(f"\n{Fore.CYAN}{'='*60}")
            print(f"{Fore.CYAN}🔄 High-Frequency Bot Cycle")
            print(f"{Fore.CYAN}{'='*60}")
            print(f"{Fore.YELLOW}⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Get current price
            current_price = self.get_current_price()
            if current_price is None:
                print(f"{Fore.RED}❌ Failed to get current price")
                return
            
            print(f"{Fore.CYAN}💰 Current Price: ${current_price:.4f}")
            
            # Check risk management
            if self.check_risk_management():
                return
            
            # Check if we should start a burst
            if self.should_start_burst():
                self.start_trading_burst(current_price)
            else:
                print(f"{Fore.YELLOW}⏸️ Waiting for next burst opportunity")
            
            # Display statistics
            print(f"\n{Fore.CYAN}📊 Bot Statistics:")
            print(f"{Fore.CYAN}💰 Daily Volume: ${self.daily_volume:,.2f} / ${DAILY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}💰 Hourly Volume: ${self.hourly_volume:,.2f} / ${HOURLY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}📈 Daily Trades: {self.daily_trades}")
            print(f"{Fore.CYAN}📈 Hourly Trades: {self.hourly_trades}")
            print(f"{Fore.CYAN}📊 Total Volume: ${self.total_volume_generated:,.2f}")
            print(f"{Fore.CYAN}📊 Success Rate: {(self.successful_trades / (self.successful_trades + self.failed_trades) * 100):.1f}%")
            print(f"{Fore.CYAN}📊 Daily PnL: {self.daily_pnl:.2f}%")
            print(f"{Fore.CYAN}⚡ Bursts Completed: {self.burst_count}")
            
            # Progress indicators
            daily_progress = (self.daily_volume / DAILY_VOLUME_TARGET) * 100
            hourly_progress = (self.hourly_volume / HOURLY_VOLUME_TARGET) * 100
            
            print(f"{Fore.CYAN}📊 Daily Progress: {daily_progress:.1f}%")
            print(f"{Fore.CYAN}📊 Hourly Progress: {hourly_progress:.1f}%")
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in bot cycle: {e}")
            print(f"{Fore.RED}🟥 Stack trace:\n{traceback.format_exc()}")

def main():
    """Main function to run the high-frequency bot"""
    print(f"{Fore.CYAN}🚀 Starting Aster High-Frequency Volume Bot")
    print(f"{Fore.CYAN}{'='*60}")
    
    # Create bot instance
    bot = AsterHighFrequencyBot()
    
    # Run initial cycle
    bot.run_bot_cycle()
    
    # Schedule bot to run every 2 minutes
    import schedule
    schedule.every(2).minutes.do(bot.run_bot_cycle)
    
    # Schedule hourly reset
    schedule.every().hour.do(bot.reset_hourly_stats)
    
    print(f"{Fore.GREEN}✅ Bot scheduled to run every 2 minutes")
    print(f"{Fore.GREEN}🎯 Daily Target: ${DAILY_VOLUME_TARGET:,.2f}")
    print(f"{Fore.GREEN}🎯 Hourly Target: ${HOURLY_VOLUME_TARGET:,.2f}")
    print(f"{Fore.GREEN}⚡ Trades per Second: {TRADES_PER_SECOND}")
    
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
