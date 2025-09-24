"""
Aster Exchange MM02 Bot - Liquidation Hunter
Based on Hyperliquid MM02 strategy, adapted for Aster Exchange
"""

import sys
import os
import time
import schedule
import json
import pandas as pd
import numpy as np
import traceback
from termcolor import colored
import colorama
from colorama import Fore, Back, Style
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv
import uuid
import pathlib
import io
import contextlib
from aster_api import AsterAPI
from aster_funcs import AsterFuncs
from api import MoonDevAPI

# Initialize colorama for terminal colors
colorama.init(autoreset=True)

# Load environment variables from .env file
load_dotenv()

# Get API keys from environment variables
ASTER_API_KEY = os.getenv('ASTER_API_KEY')
ASTER_API_SECRET = os.getenv('ASTER_API_SECRET')
MOONDEV_API_KEY = os.getenv('MOONDEV_API_KEY')

# Moon Dev ASCII Art Banner
MOON_DEV_BANNER = f"""{Fore.CYAN}
    /\\  /\\  ___  _ __  _ __   ___ _ __   ___ _ __ 
   / /_/ / / _ \\| '_ \\| '_ \\ / _ \\ '_ \\ / _ \\ '__|
  / __  /| (_) | | | | | | |  __/ | | |  __/ |   
  \\/ /_/  \\___/|_| |_|_| |_|\\___|_| |_|\\___|_|   
{Fore.MAGENTA} Aster Exchange Liquidation Hunter Bot {Fore.RESET}
"""

##### CONFIGURATION #####
# Symbol to trade
symbol = 'SOLUSDT'  # Default symbol, can be changed as needed
LEVERAGE = 5  # Leverage to use for trading
POSITION_SIZE_USD = 10  # Position size in USD

# Constants
LIQUIDATION_LOOKBACK_MINUTES = 5  # Time period to look back for liquidations
LIQUIDATION_TRIGGER_AMOUNT = 10  # $10k trigger amount for liquidations
PENDING_LIQUIDATION_PRICE_MOVE_PERCENT = 2  # Percentage price move to analyze for potential pending liquidations

# Take profit and stop loss settings
TAKE_PROFIT_PERCENT = 1  # Take profit percentage
STOP_LOSS_PERCENT = -6.0  # Stop loss percentage

# Configuration
MIN_POSITION_VALUE = 25000  # Only track positions with value >= $25,000
TOP_N_POSITIONS = 25  # Number of top positions to display
HIGHLIGHT_THRESHOLD = 2000000  # $2 million
TOKENS_TO_ANALYZE = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT']

# Time-based profit tracking settings
PROFIT_PER_MINUTE_TARGET = 0.2  # Take profit at 0.2% profit per minute
PROFIT_PER_MINUTE_STOP = -1.0  # Stop loss at -1.0% profit per minute
MIN_TIME_IN_POSITION = 1  # Minimum minutes to hold position
MAX_TIME_IN_POSITION = 120000  # Maximum minutes to hold position

# Data storage for position tracking
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
POSITIONS_FILE = os.path.join(DATA_DIR, "position_history.csv")

# Global variables
position_entry_time = None
position_entry_value = None
position_entry_price = None

# Initialize API clients
api = AsterAPI(ASTER_API_KEY, ASTER_API_SECRET)
funcs = AsterFuncs(api)
moondev_api = MoonDevAPI(api_key=MOONDEV_API_KEY)

# Trading recommendation state
trading_bias = None  # 'long' or 'short'
recommendation_text = "Waiting for initial analysis..."
last_analysis_time = None
ANALYSIS_INTERVAL_MINUTES = 15  # How often to refresh the bias analysis

# DataFrame to track positions
positions_df = None

##### QUIET WRAPPERS #####
def quiet_pnl_close(symbol, target, max_loss):
    """Wrapper for pnl_close that suppresses verbose output."""
    old_stdout = sys.stdout
    new_stdout = io.StringIO()
    sys.stdout = new_stdout
    
    try:
        result = funcs.pnl_close(symbol, target, max_loss)
    finally:
        sys.stdout = old_stdout
    
    captured_output = new_stdout.getvalue()
    
    if "closing position WIN" in captured_output:
        print(f"{Fore.GREEN}✅ Position closed for profit target reached ({target}%)")
        return True
    elif "closing position LOSS" in captured_output:
        print(f"{Fore.RED}⛔ Position closed for stop loss reached ({max_loss}%)")
        return True
    else:
        return False

def quiet_get_position(symbol):
    """Wrapper for get_position that suppresses verbose output."""
    old_stdout = sys.stdout
    new_stdout = io.StringIO()
    sys.stdout = new_stdout
    
    try:
        result = funcs.get_position(symbol)
    finally:
        sys.stdout = old_stdout
    
    return result

# ===== POSITION TRACKING =====
def init_positions_tracker():
    """Initialize the positions tracker and load existing data"""
    global positions_df
    
    # Create data directory if it doesn't exist
    pathlib.Path(DATA_DIR).mkdir(parents=True, exist_ok=True)
    
    if os.path.exists(POSITIONS_FILE):
        try:
            positions_df = pd.read_csv(POSITIONS_FILE)
            positions_df['entry_time'] = pd.to_datetime(positions_df['entry_time'])
            positions_df['exit_time'] = pd.to_datetime(positions_df['exit_time'])
            print(f"{Fore.GREEN}✅ Loaded {len(positions_df)} position records from {POSITIONS_FILE}")
        except Exception as e:
            print(f"{Fore.RED}❌ Error loading positions file: {str(e)}")
            positions_df = create_empty_positions_df()
    else:
        positions_df = create_empty_positions_df()
        save_positions()
        print(f"{Fore.GREEN}✅ Created new positions tracker file at {POSITIONS_FILE}")

def create_empty_positions_df():
    """Create an empty positions DataFrame with the correct columns"""
    return pd.DataFrame(columns=[
        'position_id',
        'symbol',
        'side',
        'entry_time',
        'exit_time',
        'entry_price',
        'exit_price',
        'size',
        'leverage',
        'entry_value_usd',
        'exit_value_usd',
        'pnl_percent',
        'pnl_usd',
        'time_in_position_min',
        'ppm',
        'is_active'
    ])

def save_positions():
    """Save positions DataFrame to CSV file"""
    try:
        positions_df.to_csv(POSITIONS_FILE, index=False)
        print(f"{Fore.GREEN}✅ Saved positions data to {POSITIONS_FILE}")
    except Exception as e:
        print(f"{Fore.RED}❌ Error saving positions file: {str(e)}")

def get_active_position(symbol_to_check=None):
    """Get the currently active position for the given symbol"""
    global positions_df
    
    if positions_df is None:
        init_positions_tracker()
    
    # Filter for active positions
    active_positions = positions_df[positions_df['is_active'] == True]
    
    # Filter by symbol if specified
    if symbol_to_check:
        active_positions = active_positions[active_positions['symbol'] == symbol_to_check]
    
    if len(active_positions) > 0:
        return active_positions.iloc[0]
    else:
        return None

def record_position_entry(symbol, side, entry_price, size, leverage, entry_value_usd):
    """Record a new position entry"""
    global positions_df
    
    if positions_df is None:
        init_positions_tracker()
    
    new_position = {
        'position_id': str(uuid.uuid4()),
        'symbol': symbol,
        'side': side,
        'entry_time': datetime.now(),
        'exit_time': pd.NaT,
        'entry_price': entry_price,
        'exit_price': np.nan,
        'size': size,
        'leverage': leverage,
        'entry_value_usd': entry_value_usd,
        'exit_value_usd': np.nan,
        'pnl_percent': np.nan,
        'pnl_usd': np.nan,
        'time_in_position_min': np.nan,
        'ppm': np.nan,
        'is_active': True
    }
    
    positions_df = pd.concat([positions_df, pd.DataFrame([new_position])], ignore_index=True)
    save_positions()

def record_position_exit(position_id, exit_price, pnl_percent, pnl_usd):
    """Record a position exit"""
    global positions_df
    
    if positions_df is None:
        init_positions_tracker()
    
    if position_id not in positions_df['position_id'].values:
        print(f"{Fore.RED}❌ Position ID not found: {position_id}")
        return False
    
    # Find the position and update it
    idx = positions_df[positions_df['position_id'] == position_id].index[0]
    
    positions_df.loc[idx, 'exit_time'] = datetime.now()
    positions_df.loc[idx, 'exit_price'] = exit_price
    positions_df.loc[idx, 'pnl_percent'] = pnl_percent
    positions_df.loc[idx, 'pnl_usd'] = pnl_usd
    positions_df.loc[idx, 'is_active'] = False
    
    # Calculate time in position
    entry_time = positions_df.loc[idx, 'entry_time']
    exit_time = positions_df.loc[idx, 'exit_time']
    time_in_position_min = (exit_time - entry_time).total_seconds() / 60
    positions_df.loc[idx, 'time_in_position_min'] = time_in_position_min
    
    # Calculate PPM (Profit Per Minute)
    if time_in_position_min > 0:
        positions_df.loc[idx, 'ppm'] = pnl_percent / time_in_position_min
    
    save_positions()
    
    print(f"{Fore.GREEN}✅ Recorded position exit: {positions_df.loc[idx, 'symbol']} {'LONG' if positions_df.loc[idx, 'side'] == 'long' else 'SHORT'}")
    print(f"{Fore.GREEN}⏱️ Time in position: {time_in_position_min:.2f} minutes")
    print(f"{Fore.GREEN}💰 PnL: {pnl_percent:.2f}% (${pnl_usd:.2f})")
    
    return True

# ===== MAIN BOT FUNCTIONS =====
def print_banner():
    """Print Moon Dev banner with a random quote"""
    print(MOON_DEV_BANNER)
    print(f"{Fore.CYAN}{'='*80}")
    print(f"{Fore.YELLOW}🌕 Moon Dev Liquidation Hunter Bot is starting up! 🚀")
    print(f"{Fore.YELLOW}💰 Trading {symbol} with {LEVERAGE}x leverage")
    print(f"{Fore.YELLOW}📈 Position size: ${POSITION_SIZE_USD} USD")
    print(f"{Fore.CYAN}{'='*80}\n")

def analyze_market():
    """Analyze market conditions and set trading bias based on liquidation risk analysis
    For Aster Exchange, we'll use a simplified approach based on price action"""
    global trading_bias, recommendation_text, last_analysis_time
    
    print(f"\n{Fore.CYAN}{'='*80}")
    print(f"{Fore.CYAN}{'='*25} ⚪ MARKET ANALYSIS ⚪ {'='*25}")
    print(f"{Fore.CYAN}{'='*80}")
    
    try:
        # Get market data for analysis
        analysis_data = {}
        
        for token in TOKENS_TO_ANALYZE:
            try:
                # Get ticker data
                ticker = api.get_ticker_24hr(token)
                current_price = float(ticker['lastPrice'])
                price_change_pct = float(ticker['priceChangePercent'])
                volume = float(ticker['volume'])
                
                # Get orderbook imbalance
                orderbook = api.get_orderbook(token, limit=20)
                total_bid_volume = sum(float(bid[1]) for bid in orderbook['bids'])
                total_ask_volume = sum(float(ask[1]) for ask in orderbook['asks'])
                
                imbalance = (total_bid_volume - total_ask_volume) / (total_bid_volume + total_ask_volume) * 100
                
                analysis_data[token] = {
                    'price': current_price,
                    'change_24h': price_change_pct,
                    'volume': volume,
                    'orderbook_imbalance': imbalance
                }
                
                print(f"{Fore.YELLOW}💡 {token}: ${current_price:,.2f} | 24h Change: {price_change_pct:+.2f}% | Imbalance: {imbalance:+.2f}")
                
            except Exception as e:
                print(f"{Fore.RED}❌ Error analyzing {token}: {str(e)}")
                continue
        
        # Determine trading bias based on market conditions
        # This is a simplified version - you can enhance with more sophisticated logic
        avg_imbalance = np.mean([data['orderbook_imbalance'] for data in analysis_data.values()])
        avg_change = np.mean([data['change_24h'] for data in analysis_data.values()])
        
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}{'='*30} TRADING RECOMMENDATIONS {'='*30}")
        print(f"{Fore.CYAN}{'='*80}")
        
        if avg_imbalance > 5:
            trading_bias = 'long'
            recommendation_text = f"LONG THE MARKET (Avg orderbook imbalance: {avg_imbalance:+.2f}%)"
            print(f"{Back.GREEN}{Fore.BLACK}{Style.BRIGHT}MARKET RECOMMENDATION: {recommendation_text}{Style.RESET_ALL}")
        elif avg_imbalance < -5:
            trading_bias = 'short'
            recommendation_text = f"SHORT THE MARKET (Avg orderbook imbalance: {avg_imbalance:+.2f}%)"
            print(f"{Back.RED}{Fore.BLACK}{Style.BRIGHT}MARKET RECOMMENDATION: {recommendation_text}{Style.RESET_ALL}")
        else:
            trading_bias = 'neutral'
            recommendation_text = f"NEUTRAL - Wait for better setup (Avg imbalance: {avg_imbalance:+.2f}%)"
            print(f"{Back.YELLOW}{Fore.BLACK}{Style.BRIGHT}MARKET RECOMMENDATION: {recommendation_text}{Style.RESET_ALL}")
        
        last_analysis_time = datetime.now()
        return True
        
    except Exception as e:
        print(f"{Fore.RED}❌ Error during market analysis: {str(e)}")
        print(f"{Fore.RED}❌ Stack trace:\n{traceback.format_exc()}")
        return False

def get_recent_liquidations():
    """Get recent liquidations from Moon Dev API"""
    try:
        # Fetch liquidation data from Moon Dev API
        liquidations = moondev_api.get_liquidation_data(limit=1000)
        
        if liquidations is None:
            print(f"{Fore.RED}❌ Failed to fetch liquidation data")
            return None, 0, 0
        
        # Extract symbol name without USDT suffix for comparison
        symbol_base = symbol.replace('USDT', '')
        
        # Filter to our symbol
        symbol_liquidations = liquidations[liquidations.iloc[:, 0] == symbol_base]
        
        if symbol_liquidations.empty:
            print(f"{Fore.YELLOW}⚠️ No liquidations found for {symbol_base}")
            return None, 0, 0
        
        # Convert to milliseconds timestamp
        current_time_ms = int(datetime.now().timestamp() * 1000)
        cutoff_time_ms = current_time_ms - (LIQUIDATION_LOOKBACK_MINUTES * 60 * 1000)
        
        # Filter liquidations within the lookback period using the timestamp column (index 10)
        recent_liquidations = symbol_liquidations[symbol_liquidations.iloc[:, 10].astype(float) >= cutoff_time_ms]
        
        if recent_liquidations.empty:
            return None, 0, 0
        
        # Separate long and short liquidations
        # Long liquidations have side == "SELL", Short liquidations have side == "BUY"
        long_liqs = recent_liquidations[recent_liquidations.iloc[:, 1] == "SELL"]
        short_liqs = recent_liquidations[recent_liquidations.iloc[:, 1] == "BUY"]
        
        # Calculate totals
        long_liq_amount = long_liqs.iloc[:, 11].astype(float).sum() if not long_liqs.empty else 0
        short_liq_amount = short_liqs.iloc[:, 11].astype(float).sum() if not short_liqs.empty else 0
        
        return recent_liquidations, long_liq_amount, short_liq_amount
        
    except Exception as e:
        print(f"{Fore.RED}❌ Error getting liquidations: {str(e)}")
        return None, 0, 0

def should_enter_trade(long_liq_amount, short_liq_amount):
    """Determine if we should enter a trade based on liquidation data"""
    if trading_bias is None or trading_bias == 'neutral':
        return False, "No trading bias set or neutral market"
    
    if trading_bias == 'short' and short_liq_amount >= LIQUIDATION_TRIGGER_AMOUNT:
        return True, f"ENTER SHORT - Short liquidations (${short_liq_amount:,.2f}) exceeding threshold"
    
    if trading_bias == 'long' and long_liq_amount >= LIQUIDATION_TRIGGER_AMOUNT:
        return True, f"ENTER LONG - Long liquidations (${long_liq_amount:,.2f}) exceeding threshold"
    
    return False, f"Waiting for liquidations to exceed ${LIQUIDATION_TRIGGER_AMOUNT:,.2f}"

def ppm_close(symbol, target_ppm, stop_ppm, min_time, max_time):
    """Close position based on Profit Per Minute (PPM) metrics"""
    print(f'{Fore.CYAN}🔍 Checking time-based PnL conditions...')
    
    positions, im_in_pos, pos_size, pos_sym, current_price, pnl_perc, is_long = quiet_get_position(symbol)
    
    if not im_in_pos:
        print(f'{Fore.YELLOW}⚠️ No active position')
        return False
    
    active_position = get_active_position(symbol)
    
    if active_position is None:
        print(f'{Fore.YELLOW}⚠️ No active position in tracker, recording now')
        side = 'long' if is_long else 'short'
        entry_value = abs(pos_size * current_price)
        record_position_entry(symbol, side, current_price, pos_size, LEVERAGE, entry_value)
        return False
    
    current_time = datetime.now()
    elapsed_minutes = (current_time - active_position['entry_time']).total_seconds() / 60
    ppm = pnl_perc / elapsed_minutes if elapsed_minutes > 0 else 0
    
    print(f"\n{Fore.CYAN}{'='*80}")
    print(f"{Fore.CYAN}{'='*30} POSITION METRICS {'='*30}")
    print(f"{Fore.CYAN}{'='*80}")
    print(f"{Fore.YELLOW}⚪ {symbol} {'LONG' if is_long else 'SHORT'} | Size: {pos_size}")
    print(f"{Fore.CYAN}⏱️ Time in position: {elapsed_minutes:.2f} minutes")
    print(f"{Fore.MAGENTA}💰 Current PnL: {pnl_perc:.2f}%")
    print(f"{Fore.GREEN}📈 Profit Per Minute: {ppm:.4f}%/min")
    print(f"{Fore.YELLOW}🎯 Target: {target_ppm}%/min | Stop: {stop_ppm}%/min")
    
    # Check if we've reached max time
    if elapsed_minutes >= max_time:
        print(f"{Fore.YELLOW}⚠️ Max time in position reached, closing position")
        funcs.kill_switch(pos_sym)
        position_id = active_position['position_id']
        pnl_usd = pnl_perc * active_position['entry_value_usd'] / 100
        record_position_exit(position_id, current_price, pnl_perc, pnl_usd)
        return True
    
    # Check if we haven't held long enough
    if elapsed_minutes < min_time:
        print(f"{Fore.YELLOW}⚠️ Position held for less than minimum time, holding...")
        return False
    
    # Check if we've hit target PPM
    if ppm >= target_ppm:
        print(f"{Fore.GREEN}✅ Profit Per Minute target reached! Closing position")
        funcs.kill_switch(pos_sym)
        position_id = active_position['position_id']
        pnl_usd = pnl_perc * active_position['entry_value_usd'] / 100
        record_position_exit(position_id, current_price, pnl_perc, pnl_usd)
        return True
    
    # Check if we've hit stop PPM
    if ppm <= stop_ppm:
        print(f"{Fore.RED}❌ Profit Per Minute below stop threshold! Closing position")
        funcs.kill_switch(pos_sym)
        position_id = active_position['position_id']
        pnl_usd = pnl_perc * active_position['entry_value_usd'] / 100
        record_position_exit(position_id, current_price, pnl_perc, pnl_usd)
        return True
    
    print(f"{Fore.YELLOW}⏳ PPM metrics within acceptable range, maintaining position")
    return False

def place_order_with_retry(symbol, side, pos_size, initial_price, max_attempts=5):
    """
    Place an order with retry logic and progressive pricing
    Returns True if order filled, False otherwise
    """
    attempt = 0
    while attempt < max_attempts:
        attempt += 1
        # Get fresh market data
        ask, bid, orderbook = funcs.ask_bid(symbol)
        
        # Determine order price based on attempt
        if side == 'BUY':
            if attempt == 1:
                order_price = bid
            elif attempt == 2:
                order_price = bid + 0.01
            elif attempt == 3:
                order_price = (bid + ask) / 2
            else:
                order_price = ask
        else:  # SELL
            if attempt == 1:
                order_price = ask
            elif attempt == 2:
                order_price = ask - 0.01
            elif attempt == 3:
                order_price = (bid + ask) / 2
            else:
                order_price = bid
        
        print(f"{Fore.YELLOW}📝 Placing {side} order (Attempt {attempt}/{max_attempts})...")
        print(f"{Fore.CYAN}💰 Price: ${order_price:.2f} (Bid: ${bid:.2f}, Ask: ${ask:.2f})")
        
        try:
            order_result = funcs.limit_order(symbol, side, pos_size, order_price, False)
            order_id = order_result.get('orderId')
            
            print(f"{Fore.GREEN}✅ Order placed! ID: {order_id}")
            
            # Wait for fill
            print(f"{Fore.YELLOW}⏰ Waiting 10 seconds for order to fill...")
            time.sleep(10)
            
            # Check if we have a position now
            positions, in_position, size, sym, current_price, pnl_percent, is_long = quiet_get_position(symbol)
            
            if in_position:
                print(f"{Fore.GREEN}✅ Position filled!")
                return True
            else:
                # Check if order is still open
                open_orders = api.get_open_orders(symbol)
                still_open = any(o.get('orderId') == order_id for o in open_orders)
                
                if still_open:
                    print(f"{Fore.YELLOW}⚠️ Order not filled, canceling and retrying...")
                    api.cancel_order(symbol, order_id=order_id)
                    time.sleep(2)
        
        except Exception as e:
            print(f"{Fore.RED}❌ Error placing order: {e}")
    
    print(f"{Fore.RED}❌ Failed to get position filled after {max_attempts} attempts")
    return False

def bot():
    """Main bot function that runs on each cycle"""
    try:
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}{'='*25} 🌕 Moon Dev's Liquidation Hunter {'='*25}")
        print(f"{Fore.CYAN}{'='*80}")
        print(f"{Fore.YELLOW}📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Check if we need to refresh our market analysis
        global last_analysis_time
        if last_analysis_time is None or (datetime.now() - last_analysis_time).total_seconds() / 60 >= ANALYSIS_INTERVAL_MINUTES:
            print(f"{Fore.YELLOW}🔄 Time to refresh market analysis...")
            analyze_market()
        else:
            minutes_since_analysis = (datetime.now() - last_analysis_time).total_seconds() / 60
            print(f"{Fore.YELLOW}✅ Using existing analysis from {minutes_since_analysis:.1f} minutes ago")
            print(f"{Fore.YELLOW}❤️ Current bias: {trading_bias.upper() if trading_bias else 'None'}")
            print(f"{Fore.YELLOW}💡 {recommendation_text}")
        
        # Check for existing positions
        print(f"{Fore.CYAN}🔍 Checking for existing positions...")
        positions, im_in_pos, mypos_size, pos_sym, entry_px, pnl_perc, is_long = quiet_get_position(symbol)
        active_position = get_active_position(symbol)
        
        # Record position entry if we're in position but not tracking it
        if im_in_pos and active_position is None:
            side = 'long' if is_long else 'short'
            entry_value = abs(mypos_size * entry_px)
            record_position_entry(symbol, side, entry_px, mypos_size, LEVERAGE, entry_value)
            active_position = get_active_position(symbol)
        
        if im_in_pos:
            print(f"{Fore.GREEN}✅ In position, checking PnL for close conditions...")
            # Check time-based PPM close conditions
            ppm_closed = ppm_close(symbol, 
                                 PROFIT_PER_MINUTE_TARGET, 
                                 PROFIT_PER_MINUTE_STOP, 
                                 MIN_TIME_IN_POSITION, 
                                 MAX_TIME_IN_POSITION)
            
            if not ppm_closed:
                print(f"{Fore.YELLOW}🔍 Checking traditional take profit/stop loss...")
                quiet_pnl_close(symbol, TAKE_PROFIT_PERCENT, STOP_LOSS_PERCENT)
            return
        else:
            print(f"{Fore.YELLOW}🔍 Not in position, looking for entry opportunities...")
            if active_position is not None:
                print(f"{Fore.YELLOW}⚠️ Position not found on exchange but tracked. Marking as closed.")
                position_id = active_position['position_id']
                exit_price = active_position['entry_price']
                record_position_exit(position_id, exit_price, 0, 0)
        
        # Look for entry signals
        print(f"\n{Fore.CYAN}🔍 Looking for liquidations on {symbol}...")
        recent_liquidations, long_liq_amount, short_liq_amount = get_recent_liquidations()
        
        if recent_liquidations is not None:
            print(f"{Fore.GREEN}💰 Est. LONG Liquidations: ${long_liq_amount:,.2f}")
            print(f"{Fore.RED}💰 Est. SHORT Liquidations: ${short_liq_amount:,.2f}")
        
        should_enter, entry_message = should_enter_trade(long_liq_amount, short_liq_amount)
        print(f"{Fore.CYAN}📊 {entry_message}")
        
        if should_enter and not im_in_pos and trading_bias != 'neutral':
            # Check account balance first
            print(f"{Fore.YELLOW}💰 Checking account balance...")
            try:
                account_info = api.get_account_info()
                available_balance = float(account_info.get('availableBalance', 0))
                print(f"{Fore.GREEN}💰 Available Balance: ${available_balance:.2f}")
                
                if available_balance < POSITION_SIZE_USD:
                    print(f"{Fore.YELLOW}⚠️ Low balance, adjusting position size to ${available_balance * 0.5:.2f}")
                    actual_position_size = available_balance * 0.5
                else:
                    actual_position_size = POSITION_SIZE_USD
            except:
                actual_position_size = POSITION_SIZE_USD
            
            # Get orderbook data
            print(f"\n{Fore.CYAN}📊 Fetching orderbook data...")
            ask, bid, orderbook = funcs.ask_bid(symbol)
            print(f"{Fore.GREEN}💰 Current price - Ask: ${ask:.2f}, Bid: ${bid:.2f}")
            
            # Adjust leverage and position size
            print(f"{Fore.CYAN}⚙️ Adjusting leverage and position size...")
            lev, pos_size = funcs.adjust_leverage_usd_size(symbol, actual_position_size, LEVERAGE)
            print(f"{Fore.YELLOW}⚖️ Leverage: {lev}x | Position size: {pos_size}")
            
            # Cancel all existing orders
            print(f"{Fore.YELLOW}🗑️ Cancel all existing orders...")
            funcs.cancel_all_orders(symbol)
            print(f"{Fore.YELLOW}✅ Canceled all existing orders")
            
            # Place order with retry logic
            print(f"{Fore.CYAN}📝 Place order with retry logic...")
            if trading_bias == 'short':
                order_filled = place_order_with_retry(symbol, 'SELL', pos_size, ask)
                if order_filled:
                    record_position_entry(symbol, 'short', ask, pos_size, lev, pos_size * ask)
            else:  # trading_bias == 'long'
                order_filled = place_order_with_retry(symbol, 'BUY', pos_size, bid)
                if order_filled:
                    record_position_entry(symbol, 'long', bid, pos_size, lev, pos_size * bid)
            
            # Summary of entry parameters
            print(f"\n{Fore.CYAN}{'='*80}")
            print(f"{Fore.CYAN}{'='*30} ENTRY PARAMETERS {'='*30}")
            print(f"{Fore.CYAN}{'='*80}")
            print(f"{Fore.YELLOW}⚪ {symbol} {'LONG' if trading_bias == 'long' else 'SHORT'} | Size: {pos_size}")
            print(f"{Fore.CYAN}⏱️ Min time: {MIN_TIME_IN_POSITION} min, Max time: {MAX_TIME_IN_POSITION} min")
            print(f"{Fore.MAGENTA}💰 Take profit: {TAKE_PROFIT_PERCENT}%, Stop loss: {STOP_LOSS_PERCENT}%")
            print(f"{Fore.GREEN}📈 PPM Target: {PROFIT_PER_MINUTE_TARGET}%/min | Stop: {PROFIT_PER_MINUTE_STOP}%/min")
            print(f"{Fore.CYAN}{'='*80}\n")
        else:
            print(f"{Fore.YELLOW}❌ Conditions not met for entry, continuing to monitor...")
            print(f"\n{Fore.MAGENTA}🌕 Thanks for using Moon Dev Trading Bots! 🤖")
    
    except Exception as e:
        print(f"{Fore.RED}❌ Error in bot execution: {str(e)}")
        print(f"{Fore.RED}🟥 Stack trace:\n{traceback.format_exc()}")

def display_position_stats():
    """Display statistics for all closed positions"""
    global positions_df
    
    if positions_df is None or len(positions_df) == 0:
        print(f"{Fore.YELLOW}📖 No position history available yet")
        return
    
    closed_positions = positions_df[positions_df['is_active'] == False].copy()
    
    if len(closed_positions) == 0:
        print(f"{Fore.YELLOW}📖 No closed positions in history yet")
        return
    
    print(f"\n{Fore.CYAN}{'='*100}")
    print(f"{Fore.CYAN}{'='*35} 📊 POSITION HISTORY SUMMARY {'='*35}")
    print(f"{Fore.CYAN}{'='*100}")
    
    # Calculate statistics
    total_trades = len(closed_positions)
    winning_trades = len(closed_positions[closed_positions['pnl_percent'] > 0])
    losing_trades = len(closed_positions[closed_positions['pnl_percent'] <= 0])
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
    
    avg_pnl = closed_positions['pnl_percent'].mean()
    avg_pnl_usd = closed_positions['pnl_usd'].mean()
    avg_time = closed_positions['time_in_position_min'].mean()
    avg_ppm = closed_positions['ppm'].mean()
    
    print(f"{Fore.YELLOW}📊 Total Trades: {total_trades}")
    print(f"{Fore.GREEN}✅ Winning Trades: {winning_trades} ({win_rate:.1f}%)")
    print(f"{Fore.RED}❌ Losing Trades: {losing_trades} ({100-win_rate:.1f}%)")
    print(f"{Fore.CYAN}💰 Average PnL: {avg_pnl:.2f}% (${avg_pnl_usd:.2f})")
    print(f"{Fore.CYAN}⏳ Average Time in Position: {avg_time:.2f} minutes")
    print(f"{Fore.CYAN}🚀 Average Profit Per Minute: {avg_ppm:.4f}%/min")
    
    print(f"\n{Fore.CYAN}{'='*35} RECENT CLOSED POSITIONS {'='*35}")
    
    # Show recent positions
    recent_positions = closed_positions.sort_values('exit_time', ascending=False).head(5)
    
    for idx, pos in recent_positions.iterrows():
        time_str = pos['exit_time'].strftime('%Y-%m-%d %H:%M:%S')
        time_in_pos = pos['time_in_position_min']
        pnl = pos['pnl_percent']
        pnl_usd = pos['pnl_usd']
        color = Fore.GREEN if pnl > 0 else Fore.RED
        
        print(f"{color}⚪ {pos['symbol']} {'LONG' if pos['side'] == 'long' else 'SHORT'} | "
              f"PnL: {pnl:.2f}% (${pnl_usd:.2f}) | "
              f"Time: {time_in_pos:.2f} min | "
              f"PPM: {pos['ppm']:.4f}%/min | "
              f"Closed: {time_str}")

if __name__ == "__main__":
    # Display banner
    print_banner()
    
    # Initialize position tracker
    init_positions_tracker()
    
    # Display position statistics
    display_position_stats()
    
    # Initial market analysis
    print(f"{Fore.YELLOW}🔄 Performing initial market analysis...")
    analyze_market()
    
    # Initial bot run
    print(f"{Fore.YELLOW}🚀 Starting first bot cycle...")
    bot()
    
    # Schedule the bot to run every minute
    schedule.every(1).minutes.do(bot)
    
    # Schedule market analysis to run periodically
    schedule.every(ANALYSIS_INTERVAL_MINUTES).minutes.do(analyze_market)
    
    print(f"{Fore.GREEN}✅ Bot scheduled to run every minute")
    print(f"{Fore.GREEN}✅ Market analysis scheduled to run every {ANALYSIS_INTERVAL_MINUTES} minutes")
    
    # Main loop
    while True:
        try:
            schedule.run_pending()
            time.sleep(1)
        except Exception as e:
            print(f"{Fore.RED}❌ Encountered an error: {e}")
            print(f"{Fore.RED}⬜ Stack trace:\n{traceback.format_exc()}")
            time.sleep(10)
