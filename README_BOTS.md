# 🤖 Aster Exchange Trading Bots

## Overview
This collection of trading bots is designed specifically for Aster Exchange to maximize RH points generation for the airdrop. Each bot uses different strategies to generate volume while managing risk.

## 🚀 Available Bots

### 1. **Z-Score Mean Reversion Bot** (`zscore_mean_reversion_bot.py`)
**Strategy**: Mean reversion based on Z-Score analysis
- **Entry**: Z-Score > 2.0 (overbought) or < -2.0 (oversold)
- **Exit**: Z-Score returns to neutral zone (-0.5 to 0.5)
- **Risk Management**: 3% stop loss, 2% take profit
- **Volume Target**: $1M daily
- **Best For**: Stable markets with clear mean reversion patterns

### 2. **Volume Farming Bot** (`volume_farming_bot.py`)
**Strategy**: High-frequency volume generation
- **Multiple Strategies**: Consecutive bars, momentum reversal, volatility breakout, random direction
- **Risk Management**: 2% stop loss, 5% emergency stop
- **Volume Target**: $5M daily
- **Best For**: Maximum volume generation with controlled risk

### 3. **Multi-Strategy Bot** (`multi_strategy_bot.py`)
**Strategy**: Combined Z-Score and Volume strategies
- **Z-Score Weight**: 40% (mean reversion)
- **Volume Weight**: 60% (volume farming)
- **Risk Management**: 2% stop loss, 1.5% take profit
- **Volume Target**: $10M daily
- **Best For**: Balanced approach with maximum RH points

## 🎯 Bot Launcher (`bot_launcher.py`)
**Interactive Management**: Start, stop, and monitor all bots
- **Interactive Mode**: Manual bot management
- **Auto Mode**: Start all bots automatically
- **Status Monitoring**: Real-time bot status
- **Log Viewing**: Bot output and error logs

## 📊 Configuration

### Environment Setup
```bash
# Create .env file with your API keys
ASTER_API_KEY=your_aster_api_key
ASTER_API_SECRET=your_aster_api_secret
MOONDEV_API_KEY=your_moondev_api_key
```

### Trading Parameters
- **Symbol**: SOLUSDT (configurable)
- **Leverage**: 30-50x (high leverage for volume)
- **Position Size**: 90-95% of account equity
- **Risk Management**: Multiple stop-loss levels

## 🚀 Quick Start

### 1. **Interactive Mode** (Recommended)
```bash
python bot_launcher.py
```
- Choose which bots to run
- Monitor status in real-time
- Start/stop bots as needed

### 2. **Auto Mode** (All Bots)
```bash
python bot_launcher.py --auto
```
- Starts all enabled bots automatically
- Monitors status every 30 seconds
- Press Ctrl+C to stop all bots

### 3. **Individual Bots**
```bash
# Z-Score Mean Reversion
python zscore_mean_reversion_bot.py

# Volume Farming
python volume_farming_bot.py

# Multi-Strategy
python multi_strategy_bot.py
```

## 📈 Strategy Details

### Z-Score Mean Reversion
- **Lookback Period**: 20 bars
- **Entry Threshold**: ±2.0 Z-Score
- **Exit Threshold**: ±0.5 Z-Score
- **Frequency**: Every 1 minute
- **Volume**: Moderate (targeted entries)

### Volume Farming
- **Strategies**: 4 different approaches
- **Frequency**: Every 30 seconds
- **Volume**: High (maximum generation)
- **Risk**: Controlled with multiple stop-losses

### Multi-Strategy
- **Combination**: 40% Z-Score + 60% Volume
- **Frequency**: Every 20 seconds
- **Volume**: Very High (balanced approach)
- **Risk**: Comprehensive management

## 🛡️ Risk Management

### Multiple Stop-Loss Levels
1. **Regular Stop**: 2-3% loss
2. **Emergency Stop**: 5-8% loss
3. **Daily Loss Limit**: 5-10% of account
4. **Position Size Limits**: 90-95% of equity

### Volume Limits
- **Daily Volume Target**: $1M - $10M
- **Hourly Volume Target**: $200K - $1M
- **Trade Frequency**: 15-60 second intervals
- **Cooldown Periods**: After reaching targets

## 📊 Performance Tracking

### Real-Time Metrics
- **Daily Volume**: Current vs target
- **Daily Trades**: Number of trades executed
- **Daily PnL**: Profit/Loss percentage
- **Strategy Performance**: Individual strategy stats
- **Progress Indicators**: Visual progress bars

### Volume Farming Math
- **Net Reward**: 0.268 per $1 traded (26.8% return)
- **Break-Even Loss**: 0.268% per trade
- **Volume Cushion**: Can lose up to $344K and still profit
- **RH Points**: 2x for taker trades, 1x for maker trades

## 🔧 Customization

### Bot Parameters
```python
# Trading Parameters
SYMBOL = 'SOLUSDT'
LEVERAGE = 30
POSITION_SIZE_PCT = 95

# Z-Score Parameters
LOOKBACK_PERIOD = 20
ENTRY_THRESHOLD = 2.0
EXIT_THRESHOLD = 0.5

# Volume Targets
DAILY_VOLUME_TARGET = 10000000
HOURLY_VOLUME_TARGET = 500000
```

### Strategy Weights (Multi-Strategy Bot)
```python
ZSCORE_WEIGHT = 0.4  # 40% Z-Score
VOLUME_WEIGHT = 0.6  # 60% Volume
```

## 🚨 Safety Features

### Account Protection
- **Balance Checking**: Before every trade
- **Position Size Validation**: Prevents over-leveraging
- **Emergency Stops**: Multiple exit conditions
- **Error Handling**: Comprehensive exception management

### Volume Farming Safety
- **Loss Limits**: Maximum daily loss protection
- **Trade Frequency**: Prevents over-trading
- **Strategy Rotation**: Prevents single-strategy overexposure
- **Market Condition Adaptation**: Adjusts to volatility

## 📋 Usage Examples

### Start All Bots
```bash
python bot_launcher.py --auto
```

### Start Specific Bot
```bash
python bot_launcher.py
# Choose option 1, then select bot
```

### Monitor Performance
```bash
python bot_launcher.py
# Choose option 4 to check status
# Choose option 5 to view logs
```

## 🎯 Airdrop Optimization

### RH Points Maximization
- **Taker Trades**: 2x points (despite 3.5x fees)
- **Volume Generation**: High-frequency trading
- **Strategy Diversification**: Multiple approaches
- **Risk Management**: Protect capital while farming

### Team Coordination
- **Referral Network**: 10% of invitees' points
- **Team Boosts**: 1.2x-1.5x multiplier
- **Collective Volume**: Coordinate strategies
- **Performance Sharing**: Team-wide optimization

## 🔍 Troubleshooting

### Common Issues
1. **API Connection**: Check API keys in .env
2. **Insufficient Balance**: Reduce position size
3. **Rate Limits**: Increase trade intervals
4. **Position Errors**: Check exchange connection

### Debug Mode
```bash
# Run with verbose output
python -v zscore_mean_reversion_bot.py
```

## 📞 Support

### Bot Management
- **Status Monitoring**: Real-time bot status
- **Log Viewing**: Detailed output and errors
- **Restart Capability**: Quick bot restarts
- **Performance Tracking**: Comprehensive metrics

### Risk Management
- **Emergency Stops**: Immediate position closure
- **Loss Limits**: Daily and per-trade limits
- **Position Monitoring**: Real-time PnL tracking
- **Account Protection**: Multiple safety layers

## 🚀 Next Steps

1. **Configure API Keys**: Set up .env file
2. **Test with Small Size**: Start with minimal position sizes
3. **Monitor Performance**: Watch bot behavior closely
4. **Scale Gradually**: Increase position sizes as confidence grows
5. **Coordinate Team**: Work with team for maximum multipliers

**Remember**: This is for airdrop farming. The goal is volume generation, not necessarily profit. The airdrop rewards should exceed any trading losses.

---

**⚠️ Disclaimer**: Trading involves substantial risk. Use at your own risk and never trade with money you cannot afford to lose. These bots are designed for airdrop farming and may not be profitable on their own.
