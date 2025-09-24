"""
Test Runner for Aster Trading Bot
Provides different testing modes and configurations
"""

import os
import sys
import time
import argparse
from datetime import datetime
from test_mock_apis import MockAsterAPI, MockMoonDevAPI
from test_config import *

def run_unit_tests():
    """Run all unit tests"""
    print("🧪 Running Unit Tests...")
    print("=" * 50)
    
    import unittest
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromName('test_bot')
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    if result.wasSuccessful():
        print("\n✅ All unit tests passed!")
        return True
    else:
        print(f"\n❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        return False

def run_dry_run_test():
    """Run a dry run test without making real trades"""
    print("🌵 Running Dry Run Test...")
    print("=" * 50)
    
    # Mock the APIs
    mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
    mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
    
    # Test basic API functionality
    print("📊 Testing API connectivity...")
    
    # Test ticker data
    ticker = mock_aster_api.get_ticker_24hr(TEST_SYMBOL)
    print(f"✅ Ticker data: {ticker['lastPrice']} ({ticker['priceChangePercent']}%)")
    
    # Test orderbook data
    orderbook = mock_aster_api.get_orderbook(TEST_SYMBOL)
    print(f"✅ Orderbook: {len(orderbook['bids'])} bids, {len(orderbook['asks'])} asks")
    
    # Test account info
    account = mock_aster_api.get_account_info()
    print(f"✅ Account balance: ${account['availableBalance']}")
    
    # Test liquidation data
    liquidations = mock_moondev_api.get_liquidation_data(limit=5)
    print(f"✅ Recent liquidations: {len(liquidations)} records")
    
    # Test liquidation stats
    stats = mock_moondev_api.get_liquidation_stats(hours=1)
    print(f"✅ Liquidation stats: {stats['total_liquidations']} total, ${stats['total_amount']:,.2f} amount")
    
    print("\n🎉 Dry run test completed successfully!")
    return True

def run_simulation_test(duration_minutes=5):
    """Run a simulation test for a specified duration"""
    print(f"🎮 Running Simulation Test for {duration_minutes} minutes...")
    print("=" * 50)
    
    # Mock the APIs
    mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
    mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
    
    start_time = datetime.now()
    end_time = start_time + timedelta(minutes=duration_minutes)
    
    cycle_count = 0
    
    print(f"⏰ Simulation started at {start_time.strftime('%H:%M:%S')}")
    print(f"⏰ Will run until {end_time.strftime('%H:%M:%S')}")
    print()
    
    try:
        while datetime.now() < end_time:
            cycle_count += 1
            current_time = datetime.now()
            
            print(f"🔄 Cycle {cycle_count} - {current_time.strftime('%H:%M:%S')}")
            
            # Simulate market analysis
            ticker = mock_aster_api.get_ticker_24hr(TEST_SYMBOL)
            print(f"   📈 Price: ${ticker['lastPrice']} ({ticker['priceChangePercent']}%)")
            
            # Simulate liquidation check
            liquidations = mock_moondev_api.get_recent_liquidations(minutes=5)
            if not liquidations.empty:
                long_liqs = liquidations[liquidations['side'] == 'SELL']
                short_liqs = liquidations[liquidations['side'] == 'BUY']
                long_amount = long_liqs['amount'].sum() if not long_liqs.empty else 0
                short_amount = short_liqs['amount'].sum() if not short_liqs.empty else 0
                
                print(f"   💰 Liquidations: LONG ${long_amount:,.2f}, SHORT ${short_amount:,.2f}")
                
                # Simulate trade decision
                if long_amount > TEST_LIQUIDATION_TRIGGER_AMOUNT:
                    print(f"   🟢 LONG signal triggered! (${long_amount:,.2f} > ${TEST_LIQUIDATION_TRIGGER_AMOUNT})")
                elif short_amount > TEST_LIQUIDATION_TRIGGER_AMOUNT:
                    print(f"   🔴 SHORT signal triggered! (${short_amount:,.2f} > ${TEST_LIQUIDATION_TRIGGER_AMOUNT})")
                else:
                    print(f"   ⏳ Waiting for liquidations to exceed ${TEST_LIQUIDATION_TRIGGER_AMOUNT}")
            else:
                print("   📊 No recent liquidations found")
            
            print()
            time.sleep(10)  # 10-second cycles for simulation
    
    except KeyboardInterrupt:
        print("\n⏹️ Simulation stopped by user")
    
    print(f"✅ Simulation completed! Ran {cycle_count} cycles")
    return True

def run_configuration_test():
    """Test configuration and environment setup"""
    print("⚙️ Testing Configuration...")
    print("=" * 50)
    
    # Check if required files exist
    required_files = [
        'mm_02_aster.py',
        'aster_api.py', 
        'aster_funcs.py',
        'api.py',
        'requirements.txt'
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
        else:
            print(f"✅ {file}")
    
    if missing_files:
        print(f"❌ Missing files: {', '.join(missing_files)}")
        return False
    
    # Check Python dependencies
    print("\n📦 Checking Python dependencies...")
    try:
        import pandas
        print("✅ pandas")
    except ImportError:
        print("❌ pandas not installed")
        return False
    
    try:
        import numpy
        print("✅ numpy")
    except ImportError:
        print("❌ numpy not installed")
        return False
    
    try:
        import requests
        print("✅ requests")
    except ImportError:
        print("❌ requests not installed")
        return False
    
    try:
        import colorama
        print("✅ colorama")
    except ImportError:
        print("❌ colorama not installed")
        return False
    
    try:
        import schedule
        print("✅ schedule")
    except ImportError:
        print("❌ schedule not installed")
        return False
    
    print("\n✅ Configuration test passed!")
    return True

def main():
    """Main test runner function"""
    parser = argparse.ArgumentParser(description='Aster Trading Bot Test Runner')
    parser.add_argument('--mode', choices=['unit', 'dry-run', 'simulation', 'config', 'all'], 
                       default='all', help='Test mode to run')
    parser.add_argument('--duration', type=int, default=5, 
                       help='Simulation duration in minutes (default: 5)')
    
    args = parser.parse_args()
    
    print("🤖 Aster Trading Bot Test Runner")
    print("=" * 50)
    print(f"Mode: {args.mode}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    success = True
    
    if args.mode in ['unit', 'all']:
        success &= run_unit_tests()
        print()
    
    if args.mode in ['config', 'all']:
        success &= run_configuration_test()
        print()
    
    if args.mode in ['dry-run', 'all']:
        success &= run_dry_run_test()
        print()
    
    if args.mode in ['simulation', 'all']:
        success &= run_simulation_test(args.duration)
        print()
    
    if success:
        print("🎉 All tests completed successfully!")
        return 0
    else:
        print("❌ Some tests failed!")
        return 1

if __name__ == '__main__':
    sys.exit(main())
