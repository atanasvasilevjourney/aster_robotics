# 🧪 Aster Trading Bot Testing Guide

## Overview
This guide provides comprehensive testing strategies for the Aster Trading Bot, ensuring it works correctly before risking real money.

## 🚀 Quick Start Testing

### 1. **Configuration Test** (Start Here)
```bash
python test_runner.py --mode config
```
This checks if all required files and dependencies are installed.

### 2. **Unit Tests**
```bash
python test_runner.py --mode unit
```
Runs all unit tests to verify individual components work correctly.

### 3. **Dry Run Test**
```bash
python test_runner.py --mode dry-run
```
Tests API connectivity and basic functionality without making trades.

### 4. **Safe Mode Test** (Recommended)
```bash
python test_safe_mode.py
```
Runs the complete bot with mocked APIs - **100% safe, no real trades!**

## 📋 Testing Modes

### 🔧 Configuration Test
**Purpose**: Verify environment setup
**What it checks**:
- Required files exist
- Python dependencies installed
- Environment variables configured

**Command**: `python test_runner.py --mode config`

### 🧪 Unit Tests
**Purpose**: Test individual functions
**What it tests**:
- API mock functionality
- Position tracking logic
- Trade decision algorithms
- Data processing functions

**Command**: `python test_runner.py --mode unit`

### 🌵 Dry Run Test
**Purpose**: Test API connectivity
**What it tests**:
- Ticker data retrieval
- Orderbook data access
- Account information
- Liquidation data fetching

**Command**: `python test_runner.py --mode dry-run`

### 🛡️ Safe Mode Test (RECOMMENDED)
**Purpose**: Complete bot testing with mocked data
**What it tests**:
- Full bot initialization
- Market analysis workflow
- Liquidation detection
- Position tracking
- Trade decision logic
- Bot cycle execution

**Command**: `python test_safe_mode.py`

### 🎮 Simulation Test
**Purpose**: Extended testing over time
**What it does**:
- Runs bot cycles for specified duration
- Simulates market conditions
- Tests decision-making over time

**Command**: `python test_runner.py --mode simulation --duration 10`

### 💪 Stress Test
**Purpose**: Test performance under load
**What it does**:
- Runs multiple rapid bot cycles
- Tests error handling
- Measures performance

**Command**: `python test_safe_mode.py` (includes stress test)

## 🔧 Test Configuration

### Environment Variables
Create a `.env` file with test API keys:
```env
ASTER_API_KEY=your_test_aster_api_key
ASTER_API_SECRET=your_test_aster_api_secret
MOONDEV_API_KEY=your_test_moondev_api_key
```

### Test Settings
The test configuration uses safer settings:
- **Symbol**: SOLUSDT
- **Leverage**: 2x (lower than production)
- **Position Size**: $5 USD (smaller than production)
- **Liquidation Threshold**: $5k (lower than production)

## 📊 Understanding Test Results

### ✅ Success Indicators
- All tests pass without errors
- Mock APIs return expected data
- Bot cycles complete successfully
- Performance is within acceptable limits

### ⚠️ Warning Signs
- Some tests fail but bot still functions
- Performance is slower than expected
- Mock data doesn't match expected format

### ❌ Failure Indicators
- Critical tests fail
- Bot crashes during execution
- API connectivity issues
- Configuration problems

## 🚨 Safety Features

### Mock APIs
All tests use mock APIs that:
- Return realistic data
- Never make real trades
- Simulate market conditions
- Test error scenarios

### Test Data Isolation
- Uses separate test data directory
- Cleans up after each test
- Doesn't affect production data

### No Real Trading
- All tests are 100% safe
- No real money at risk
- No actual API calls to exchanges

## 🔍 Troubleshooting

### Common Issues

**1. Import Errors**
```
Solution: Ensure you're in the Aster directory
cd Aster
python test_runner.py
```

**2. Missing Dependencies**
```
Solution: Install requirements
pip install -r requirements.txt
```

**3. API Key Errors**
```
Solution: Create .env file with test keys
cp env_example.txt .env
# Edit .env with your test API keys
```

**4. Permission Errors**
```
Solution: Check file permissions
chmod +x test_runner.py
chmod +x test_safe_mode.py
```

### Debug Mode
Run tests with verbose output:
```bash
python -v test_runner.py --mode all
```

## 📈 Performance Benchmarks

### Expected Performance
- **Configuration Test**: < 1 second
- **Unit Tests**: < 10 seconds
- **Dry Run Test**: < 5 seconds
- **Safe Mode Test**: < 30 seconds
- **Simulation Test**: Depends on duration

### Performance Optimization
If tests are slow:
1. Check internet connection
2. Reduce simulation duration
3. Use local mock data
4. Optimize test data size

## 🎯 Testing Checklist

Before running the bot with real money:

- [ ] Configuration test passes
- [ ] Unit tests pass
- [ ] Dry run test passes
- [ ] Safe mode test passes
- [ ] Stress test passes
- [ ] Performance test passes
- [ ] All API keys are valid
- [ ] Account has sufficient balance
- [ ] Risk parameters are appropriate
- [ ] Monitoring is set up

## 🚀 Next Steps After Testing

1. **Start with Paper Trading**: Use testnet/sandbox if available
2. **Small Position Sizes**: Start with minimal amounts
3. **Monitor Closely**: Watch the first few trades carefully
4. **Gradual Scaling**: Increase position sizes slowly
5. **Regular Testing**: Re-run tests periodically

## 📞 Support

If you encounter issues:
1. Check this guide first
2. Review error messages carefully
3. Check the test logs
4. Verify your configuration
5. Test with smaller datasets

Remember: **Always test thoroughly before risking real money!**
