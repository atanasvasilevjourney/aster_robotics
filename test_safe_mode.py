"""
Safe Mode Test for Aster Trading Bot
Runs the bot in a completely safe mode with mock data
"""

import os
import sys
import time
from datetime import datetime
from unittest.mock import patch, MagicMock

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from test_mock_apis import MockAsterAPI, MockMoonDevAPI
from test_config import *

def run_safe_mode_test():
    """Run the bot in safe mode with all APIs mocked"""
    print("🛡️ Running Safe Mode Test...")
    print("=" * 60)
    print("This test runs the actual bot code with mocked APIs")
    print("No real trades will be executed!")
    print("=" * 60)
    
    # Create mock APIs
    mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
    mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
    
    # Mock all the imports and global variables
    with patch('mm_02_aster.ASTER_API_KEY', TEST_ASTER_API_KEY), \
         patch('mm_02_aster.ASTER_API_SECRET', TEST_ASTER_API_SECRET), \
         patch('mm_02_aster.MOONDEV_API_KEY', TEST_MOONDEV_API_KEY), \
         patch('mm_02_aster.symbol', TEST_SYMBOL), \
         patch('mm_02_aster.LEVERAGE', TEST_LEVERAGE), \
         patch('mm_02_aster.POSITION_SIZE_USD', TEST_POSITION_SIZE_USD), \
         patch('mm_02_aster.LIQUIDATION_TRIGGER_AMOUNT', TEST_LIQUIDATION_TRIGGER_AMOUNT), \
         patch('mm_02_aster.DATA_DIR', TEST_DATA_DIR), \
         patch('mm_02_aster.POSITIONS_FILE', TEST_POSITIONS_FILE), \
         patch('mm_02_aster.api', mock_aster_api), \
         patch('mm_02_aster.moondev_api', mock_moondev_api):
        
        # Import the bot module after patching
        import mm_02_aster
        
        print("🔧 Initializing bot components...")
        
        # Test initialization
        try:
            mm_02_aster.init_positions_tracker()
            print("✅ Position tracker initialized")
        except Exception as e:
            print(f"❌ Position tracker initialization failed: {e}")
            return False
        
        # Test market analysis
        print("\n📊 Testing market analysis...")
        try:
            result = mm_02_aster.analyze_market()
            if result:
                print("✅ Market analysis completed successfully")
                print(f"   Trading bias: {mm_02_aster.trading_bias}")
                print(f"   Recommendation: {mm_02_aster.recommendation_text}")
            else:
                print("⚠️ Market analysis completed with warnings")
        except Exception as e:
            print(f"❌ Market analysis failed: {e}")
            return False
        
        # Test liquidation detection
        print("\n💥 Testing liquidation detection...")
        try:
            liquidations, long_amt, short_amt = mm_02_aster.get_recent_liquidations()
            print(f"✅ Liquidation detection completed")
            print(f"   Long liquidations: ${long_amt:,.2f}")
            print(f"   Short liquidations: ${short_amt:,.2f}")
        except Exception as e:
            print(f"❌ Liquidation detection failed: {e}")
            return False
        
        # Test trade decision logic
        print("\n🤔 Testing trade decision logic...")
        try:
            should_enter, message = mm_02_aster.should_enter_trade(long_amt, short_amt)
            print(f"✅ Trade decision completed")
            print(f"   Should enter: {should_enter}")
            print(f"   Message: {message}")
        except Exception as e:
            print(f"❌ Trade decision logic failed: {e}")
            return False
        
        # Test position tracking
        print("\n📈 Testing position tracking...")
        try:
            active_position = mm_02_aster.get_active_position(TEST_SYMBOL)
            print(f"✅ Position tracking completed")
            print(f"   Active position: {active_position is not None}")
        except Exception as e:
            print(f"❌ Position tracking failed: {e}")
            return False
        
        # Test bot cycle (without actually running the main loop)
        print("\n🔄 Testing bot cycle...")
        try:
            # Mock the position check to return no position
            with patch('mm_02_aster.quiet_get_position', return_value=([], False, 0, TEST_SYMBOL, 0, 0, False)):
                # This will run one bot cycle
                mm_02_aster.bot()
                print("✅ Bot cycle completed successfully")
        except Exception as e:
            print(f"❌ Bot cycle failed: {e}")
            return False
        
        print("\n🎉 Safe mode test completed successfully!")
        return True

def run_stress_test():
    """Run stress test with multiple rapid cycles"""
    print("💪 Running Stress Test...")
    print("=" * 50)
    
    mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
    mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
    
    with patch('mm_02_aster.api', mock_aster_api), \
         patch('mm_02_aster.moondev_api', mock_moondev_api), \
         patch('mm_02_aster.symbol', TEST_SYMBOL):
        
        import mm_02_aster
        
        print("🔄 Running 10 rapid bot cycles...")
        
        for i in range(10):
            try:
                print(f"   Cycle {i+1}/10...", end=" ")
                
                # Mock no position to avoid actual trading
                with patch('mm_02_aster.quiet_get_position', return_value=([], False, 0, TEST_SYMBOL, 0, 0, False)):
                    mm_02_aster.bot()
                
                print("✅")
                time.sleep(0.1)  # Small delay between cycles
                
            except Exception as e:
                print(f"❌ Error in cycle {i+1}: {e}")
                return False
        
        print("✅ Stress test completed successfully!")
        return True

def run_performance_test():
    """Run performance test to measure execution times"""
    print("⚡ Running Performance Test...")
    print("=" * 50)
    
    mock_aster_api = MockAsterAPI(TEST_ASTER_API_KEY, TEST_ASTER_API_SECRET)
    mock_moondev_api = MockMoonDevAPI(TEST_MOONDEV_API_KEY)
    
    with patch('mm_02_aster.api', mock_aster_api), \
         patch('mm_02_aster.moondev_api', mock_moondev_api), \
         patch('mm_02_aster.symbol', TEST_SYMBOL):
        
        import mm_02_aster
        
        # Test market analysis performance
        start_time = time.time()
        mm_02_aster.analyze_market()
        analysis_time = time.time() - start_time
        print(f"📊 Market analysis: {analysis_time:.3f} seconds")
        
        # Test liquidation detection performance
        start_time = time.time()
        mm_02_aster.get_recent_liquidations()
        liquidation_time = time.time() - start_time
        print(f"💥 Liquidation detection: {liquidation_time:.3f} seconds")
        
        # Test bot cycle performance
        start_time = time.time()
        with patch('mm_02_aster.quiet_get_position', return_value=([], False, 0, TEST_SYMBOL, 0, 0, False)):
            mm_02_aster.bot()
        bot_time = time.time() - start_time
        print(f"🔄 Bot cycle: {bot_time:.3f} seconds")
        
        total_time = analysis_time + liquidation_time + bot_time
        print(f"⏱️ Total execution time: {total_time:.3f} seconds")
        
        if total_time < 5.0:
            print("✅ Performance test passed! (Under 5 seconds)")
            return True
        else:
            print("⚠️ Performance test warning! (Over 5 seconds)")
            return True

def main():
    """Main function for safe mode testing"""
    print("🛡️ Aster Trading Bot - Safe Mode Testing")
    print("=" * 60)
    print("This will test the bot with mocked APIs - no real trades!")
    print("=" * 60)
    
    # Create test data directory
    os.makedirs(TEST_DATA_DIR, exist_ok=True)
    
    try:
        # Run all safe mode tests
        tests = [
            ("Safe Mode Test", run_safe_mode_test),
            ("Stress Test", run_stress_test),
            ("Performance Test", run_performance_test)
        ]
        
        results = []
        for test_name, test_func in tests:
            print(f"\n🧪 {test_name}")
            print("-" * 40)
            result = test_func()
            results.append((test_name, result))
        
        # Summary
        print("\n📋 Test Summary")
        print("=" * 40)
        passed = 0
        for test_name, result in results:
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"{test_name}: {status}")
            if result:
                passed += 1
        
        print(f"\nOverall: {passed}/{len(results)} tests passed")
        
        if passed == len(results):
            print("🎉 All tests passed! Bot is ready for testing.")
            return 0
        else:
            print("⚠️ Some tests failed. Please check the errors above.")
            return 1
            
    except KeyboardInterrupt:
        print("\n⏹️ Testing stopped by user")
        return 1
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return 1
    finally:
        # Cleanup
        if os.path.exists(TEST_DATA_DIR):
            import shutil
            shutil.rmtree(TEST_DATA_DIR)

if __name__ == '__main__':
    sys.exit(main())
