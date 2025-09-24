"""
Aster Exchange Volume Generator Bot
Adapted from Base Chain volume generator for maximum RH points farming
Creates high-frequency buy/sell trades to generate volume
"""

import sys
import os
import time
import random
import json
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
LEVERAGE = 50  # Maximum leverage for volume farming
POSITION_SIZE_PCT = 95  # Percentage of account equity to use

# Volume Generation Parameters
ITERATIONS = 100  # Number of trade iterations per cycle
MIN_TRADE_INTERVAL = 2  # Minimum seconds between trades
MAX_TRADE_INTERVAL = 10  # Maximum seconds between trades
TRADE_SIZE_VARIATION = 0.8  # ±20% variation in trade size

# Volume Targets
DAILY_VOLUME_TARGET = 20000000  # Target daily volume in USD
HOURLY_VOLUME_TARGET = 1000000  # Target hourly volume in USD
MAX_TRADES_PER_HOUR = 200  # Maximum trades per hour

# Risk Management
MAX_LOSS_PER_TRADE = 1.0  # Maximum loss per trade (%)
MAX_DAILY_LOSS = 5.0  # Maximum daily loss (%)
EMERGENCY_STOP_LOSS = 10.0  # Emergency stop loss (%)

# API Initialization
api = AsterAPI(ASTER_API_KEY, ASTER_API_SECRET)
funcs = AsterFuncs(api)
moondev_api = MoonDevAPI(api_key=MOONDEV_API_KEY)

class AsterVolumeGenerator:
    def __init__(self):
        self.symbol = SYMBOL
        self.leverage = LEVERAGE
        self.position_size_pct = POSITION_SIZE_PCT
        self.iterations = ITERATIONS
        
        # Volume tracking
        self.daily_volume = 0
        self.hourly_volume = 0
        self.daily_trades = 0
        self.hourly_trades = 0
        self.daily_pnl = 0
        self.start_time = datetime.now()
        
        # Trade tracking
        self.trade_history = []
        self.current_cycle = 0
        self.last_trade_time = None
        
        # Performance metrics
        self.successful_trades = 0
        self.failed_trades = 0
        self.total_volume_generated = 0
        
        print(f"{Fore.CYAN}🚀 Aster Volume Generator Bot Initialized")
        print(f"{Fore.YELLOW}📊 Symbol: {self.symbol}")
        print(f"{Fore.YELLOW}⚖️ Leverage: {self.leverage}x")
        print(f"{Fore.YELLOW}📈 Position Size: {self.position_size_pct}%")
        print(f"{Fore.YELLOW}🔄 Iterations per Cycle: {self.iterations}")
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
        """Calculate trade size with variation"""
        balance = self.get_account_balance()
        if balance <= 0:
            return 0
        
        # Base position size
        base_value = balance * (self.position_size_pct / 100)
        
        # Add variation for more realistic trading
        variation = random.uniform(1 - TRADE_SIZE_VARIATION, 1 + TRADE_SIZE_VARIATION)
        trade_value = base_value * variation
        
        # Calculate position size
        position_size = trade_value / price
        
        return position_size
    
    def should_trade(self):
        """Check if we should place a trade"""
        current_time = datetime.now()
        
        # Check daily volume target
        if self.daily_volume >= DAILY_VOLUME_TARGET:
            return False
        
        # Check hourly volume target
        if self.hourly_volume >= HOURLY_VOLUME_TARGET:
            return False
        
        # Check hourly trade limit
        if self.hourly_trades >= MAX_TRADES_PER_HOUR:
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
    
    def execute_buy_sell_cycle(self, price):
        """Execute a complete buy-sell cycle for volume generation"""
        try:
            # Calculate trade size
            trade_size = self.calculate_trade_size(price)
            if trade_size <= 0:
                return False
            
            print(f"{Fore.CYAN}🔄 Executing buy-sell cycle...")
            print(f"{Fore.CYAN}💰 Trade Size: {trade_size:.4f} {self.symbol}")
            print(f"{Fore.CYAN}💰 Trade Value: ${trade_size * price:,.2f}")
            
            # Step 1: Buy
            print(f"{Fore.GREEN}📈 Executing BUY order...")
            buy_success = funcs.market_order(self.symbol, 'BUY', trade_size)
            
            if not buy_success:
                print(f"{Fore.RED}❌ Buy order failed")
                self.failed_trades += 1
                return False
            
            # Wait a bit between buy and sell
            wait_time = random.uniform(1, 3)
            time.sleep(wait_time)
            
            # Step 2: Sell
            print(f"{Fore.RED}📉 Executing SELL order...")
            sell_success = funcs.market_order(self.symbol, 'SELL', trade_size)
            
            if not sell_success:
                print(f"{Fore.RED}❌ Sell order failed")
                self.failed_trades += 1
                return False
            
            # Update tracking
            trade_value = trade_size * price
            self.daily_volume += trade_value * 2  # Buy + Sell
            self.hourly_volume += trade_value * 2
            self.daily_trades += 2  # Buy + Sell
            self.hourly_trades += 2
            self.total_volume_generated += trade_value * 2
            self.successful_trades += 2
            self.last_trade_time = datetime.now()
            
            # Record trade
            trade_record = {
                'timestamp': datetime.now(),
                'side': 'BUY-SELL',
                'size': trade_size,
                'price': price,
                'value': trade_value * 2,
                'success': True
            }
            self.trade_history.append(trade_record)
            
            print(f"{Fore.GREEN}✅ Buy-sell cycle completed successfully")
            print(f"{Fore.CYAN}💰 Volume Generated: ${trade_value * 2:,.2f}")
            
            return True
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in buy-sell cycle: {e}")
            self.failed_trades += 1
            return False
    
    def execute_random_trade(self, price):
        """Execute a random direction trade"""
        try:
            # Random direction
            direction = random.choice(['BUY', 'SELL'])
            trade_size = self.calculate_trade_size(price)
            
            if trade_size <= 0:
                return False
            
            print(f"{Fore.CYAN}🎲 Executing random {direction} trade...")
            print(f"{Fore.CYAN}💰 Trade Size: {trade_size:.4f} {self.symbol}")
            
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
                self.last_trade_time = datetime.now()
                
                # Record trade
                trade_record = {
                    'timestamp': datetime.now(),
                    'side': direction,
                    'size': trade_size,
                    'price': price,
                    'value': trade_value,
                    'success': True
                }
                self.trade_history.append(trade_record)
                
                print(f"{Fore.GREEN}✅ {direction} trade completed successfully")
                print(f"{Fore.CYAN}💰 Volume Generated: ${trade_value:,.2f}")
                
                return True
            else:
                print(f"{Fore.RED}❌ {direction} trade failed")
                self.failed_trades += 1
                return False
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error in random trade: {e}")
            self.failed_trades += 1
            return False
    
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
    
    def reset_hourly_stats(self):
        """Reset hourly statistics"""
        self.hourly_volume = 0
        self.hourly_trades = 0
    
    def run_volume_cycle(self):
        """Run one complete volume generation cycle"""
        try:
            print(f"\n{Fore.CYAN}{'='*60}")
            print(f"{Fore.CYAN}🔄 Volume Generation Cycle #{self.current_cycle + 1}")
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
            
            # Check if we should trade
            if not self.should_trade():
                print(f"{Fore.YELLOW}⏸️ Trading limits reached or cooldown active")
                return
            
            # Execute volume generation
            successful_cycles = 0
            failed_cycles = 0
            
            for i in range(self.iterations):
                if not self.should_trade():
                    print(f"{Fore.YELLOW}⏸️ Reached trading limits at iteration {i+1}")
                    break
                
                # Choose trade type (80% buy-sell cycles, 20% random trades)
                if random.random() < 0.8:
                    success = self.execute_buy_sell_cycle(current_price)
                else:
                    success = self.execute_random_trade(current_price)
                
                if success:
                    successful_cycles += 1
                else:
                    failed_cycles += 1
                
                # Wait between trades
                wait_time = random.uniform(MIN_TRADE_INTERVAL, MAX_TRADE_INTERVAL)
                time.sleep(wait_time)
                
                # Update price periodically
                if i % 10 == 0:
                    current_price = self.get_current_price()
                    if current_price is None:
                        break
            
            self.current_cycle += 1
            
            # Display cycle results
            print(f"\n{Fore.CYAN}📊 Cycle Results:")
            print(f"{Fore.CYAN}✅ Successful Cycles: {successful_cycles}")
            print(f"{Fore.CYAN}❌ Failed Cycles: {failed_cycles}")
            print(f"{Fore.CYAN}📈 Success Rate: {(successful_cycles / (successful_cycles + failed_cycles) * 100):.1f}%")
            
            # Display overall statistics
            print(f"\n{Fore.CYAN}📊 Overall Statistics:")
            print(f"{Fore.CYAN}💰 Daily Volume: ${self.daily_volume:,.2f} / ${DAILY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}💰 Hourly Volume: ${self.hourly_volume:,.2f} / ${HOURLY_VOLUME_TARGET:,.2f}")
            print(f"{Fore.CYAN}📈 Daily Trades: {self.daily_trades}")
            print(f"{Fore.CYAN}📈 Hourly Trades: {self.hourly_trades}")
            print(f"{Fore.CYAN}📊 Total Volume: ${self.total_volume_generated:,.2f}")
            print(f"{Fore.CYAN}📊 Success Rate: {(self.successful_trades / (self.successful_trades + self.failed_trades) * 100):.1f}%")
            print(f"{Fore.CYAN}📊 Daily PnL: {self.daily_pnl:.2f}%")
            
            # Progress indicators
            daily_progress = (self.daily_volume / DAILY_VOLUME_TARGET) * 100
            hourly_progress = (self.hourly_volume / HOURLY_VOLUME_TARGET) * 100
            
            print(f"{Fore.CYAN}📊 Daily Progress: {daily_progress:.1f}%")
            print(f"{Fore.CYAN}📊 Hourly Progress: {hourly_progress:.1f}%")
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error in volume cycle: {e}")
            print(f"{Fore.RED}🟥 Stack trace:\n{traceback.format_exc()}")

def main():
    """Main function to run the volume generator"""
    print(f"{Fore.CYAN}🚀 Starting Aster Volume Generator")
    print(f"{Fore.CYAN}{'='*60}")
    
    # Create bot instance
    bot = AsterVolumeGenerator()
    
    # Run initial cycle
    bot.run_volume_cycle()
    
    # Schedule bot to run every 5 minutes
    schedule.every(5).minutes.do(bot.run_volume_cycle)
    
    # Schedule hourly reset
    schedule.every().hour.do(bot.reset_hourly_stats)
    
    print(f"{Fore.GREEN}✅ Bot scheduled to run every 5 minutes")
    print(f"{Fore.GREEN}🎯 Daily Target: ${DAILY_VOLUME_TARGET:,.2f}")
    print(f"{Fore.GREEN}🎯 Hourly Target: ${HOURLY_VOLUME_TARGET:,.2f}")
    print(f"{Fore.GREEN}🔄 Iterations per Cycle: {ITERATIONS}")
    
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
