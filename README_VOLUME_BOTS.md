# 🚀 Aster Volume Generation Bots

## Overview
These bots are specifically designed for **maximum volume generation** on Aster Exchange to farm RH points for the airdrop. Based on the [Base Chain volume generator](https://github.com/atanasvasilevjourney/trade-volume-generator-on-base-chain) concept, adapted for Aster Exchange.

## 🎯 Volume Generation Bots

### 1. **Aster Volume Generator** (`aster_volume_generator.py`)
**Based on**: [Base Chain Volume Generator](https://github.com/atanasvasilevjourney/trade-volume-generator-on-base-chain)
- **Strategy**: High-frequency buy-sell cycles
- **Volume Target**: $20M daily
- **Frequency**: 100 iterations per cycle, every 5 minutes
- **Best For**: Maximum volume generation with controlled risk

**Key Features**:
- **Buy-Sell Cycles**: 80% of trades are complete buy-sell pairs
- **Random Trades**: 20% are random direction trades
- **Volume Amplification**: Each cycle generates 2x volume (buy + sell)
- **Risk Management**: Multiple stop-loss levels

### 2. **Aster High-Frequency Bot** (`aster_high_frequency_bot.py`)
**Strategy**: Ultra-fast volume generation with threading
- **Volume Target**: $50M daily
- **Frequency**: 2 trades per second in 30-second bursts
- **Best For**: Maximum speed and volume generation

**Key Features**:
- **Threading**: Multiple trading threads for speed
- **Burst Trading**: 30-second high-frequency bursts
- **Volume Amplification**: Buy-sell pairs for 2x volume
- **Ultra-Fast**: 2 trades per second during bursts

## 📊 Volume Generation Strategies

### **Buy-Sell Cycle Strategy**
```python
# 80% of trades use this strategy
1. Buy position
2. Wait 1-3 seconds
3. Sell position
4. Result: 2x volume generated
```

### **Random Direction Strategy**
```python
# 20% of trades use this strategy
1. Random direction (BUY or SELL)
2. Execute trade
3. Result: 1x volume generated
```

### **High-Frequency Burst Strategy**
```python
# Ultra-fast volume generation
1. Start 30-second burst
2. Execute 2 trades per second
3. Use threading for speed
4. Result: 60 trades in 30 seconds
```

## 🎯 Configuration

### **Volume Generator Settings**
```python
# Volume Generation Parameters
ITERATIONS = 100  # Trades per cycle
MIN_TRADE_INTERVAL = 2  # Min seconds between trades
MAX_TRADE_INTERVAL = 10  # Max seconds between trades
TRADE_SIZE_VARIATION = 0.8  # ±20% size variation

# Volume Targets
DAILY_VOLUME_TARGET = 20000000  # $20M daily
HOURLY_VOLUME_TARGET = 1000000  # $1M hourly
```

### **High-Frequency Bot Settings**
```python
# High-Frequency Parameters
TRADES_PER_SECOND = 2  # Max trades per second
BURST_DURATION = 30  # Seconds per burst
BURST_INTERVAL = 60  # Seconds between bursts
TRADE_SIZE_MULTIPLIER = 0.1  # Smaller trades for speed

# Volume Targets
DAILY_VOLUME_TARGET = 50000000  # $50M daily
HOURLY_VOLUME_TARGET = 5000000  # $5M hourly
```

## 🚀 Usage

### **Quick Start**
```bash
# Volume Generator (Recommended)
python aster_volume_generator.py

# High-Frequency Bot (Maximum Volume)
python aster_high_frequency_bot.py

# Bot Launcher (All Bots)
python bot_launcher.py
```

### **Bot Launcher Options**
```bash
# Interactive mode
python bot_launcher.py

# Auto mode (all bots)
python bot_launcher.py --auto
```

## 📈 Volume Generation Math

### **Volume Amplification**
- **Buy-Sell Cycle**: 2x volume (buy + sell)
- **Random Trade**: 1x volume (single direction)
- **High-Frequency**: 60 trades in 30 seconds

### **RH Points Calculation**
- **Taker Trades**: 2x RH points (despite 3.5x fees)
- **Volume Generation**: High-frequency = more points
- **Break-Even**: Can lose 0.268% per trade and still profit

### **Volume Targets**
- **Volume Generator**: $20M daily = 40M RH points
- **High-Frequency Bot**: $50M daily = 100M RH points
- **Combined**: $70M daily = 140M RH points

## 🛡️ Risk Management

### **Multiple Stop-Loss Levels**
1. **Per Trade**: 0.5-1.0% loss limit
2. **Daily Limit**: 3-5% daily loss limit
3. **Emergency Stop**: 5-10% emergency stop
4. **Position Size**: 95% of equity maximum

### **Volume Limits**
- **Daily Target**: $20M-$50M daily
- **Hourly Target**: $1M-$5M hourly
- **Trade Frequency**: 2-10 second intervals
- **Burst Control**: 30-second bursts with 60-second intervals

## 📊 Performance Tracking

### **Real-Time Metrics**
- **Daily Volume**: Current vs target
- **Hourly Volume**: Current vs target
- **Trade Count**: Daily and hourly trades
- **Success Rate**: Successful vs failed trades
- **Volume Generated**: Total volume created

### **Volume Generation Stats**
- **Buy-Sell Cycles**: Complete pairs executed
- **Random Trades**: Single direction trades
- **Burst Performance**: Trades per burst
- **Threading Performance**: Multi-threaded execution

## 🔧 Customization

### **Volume Generator Customization**
```python
# Adjust volume targets
DAILY_VOLUME_TARGET = 30000000  # $30M daily
HOURLY_VOLUME_TARGET = 2000000  # $2M hourly

# Adjust trade frequency
MIN_TRADE_INTERVAL = 1  # 1 second minimum
MAX_TRADE_INTERVAL = 5  # 5 seconds maximum

# Adjust iterations
ITERATIONS = 200  # 200 trades per cycle
```

### **High-Frequency Bot Customization**
```python
# Adjust burst parameters
BURST_DURATION = 60  # 60-second bursts
BURST_INTERVAL = 120  # 2-minute intervals
TRADES_PER_SECOND = 3  # 3 trades per second

# Adjust volume targets
DAILY_VOLUME_TARGET = 100000000  # $100M daily
```

## 🎯 Airdrop Optimization

### **RH Points Maximization**
- **Volume Focus**: Maximum volume generation
- **Taker Trades**: 2x points despite higher fees
- **High Frequency**: More trades = more points
- **Buy-Sell Cycles**: 2x volume per cycle

### **Team Coordination**
- **Referral Network**: 10% of invitees' points
- **Team Boosts**: 1.2x-1.5x multiplier
- **Collective Volume**: Coordinate strategies
- **Performance Sharing**: Team-wide optimization

## 🚨 Safety Features

### **Account Protection**
- **Balance Checking**: Before every trade
- **Position Size Validation**: Prevents over-leveraging
- **Emergency Stops**: Multiple exit conditions
- **Error Handling**: Comprehensive exception management

### **Volume Farming Safety**
- **Loss Limits**: Maximum daily loss protection
- **Trade Frequency**: Prevents over-trading
- **Burst Control**: Controlled high-frequency periods
- **Threading Safety**: Proper thread management

## 📋 Usage Examples

### **Start Volume Generator**
```bash
python aster_volume_generator.py
```

### **Start High-Frequency Bot**
```bash
python aster_high_frequency_bot.py
```

### **Start All Bots**
```bash
python bot_launcher.py --auto
```

### **Monitor Performance**
```bash
python bot_launcher.py
# Choose option 4 to check status
# Choose option 5 to view logs
```

## 🔍 Troubleshooting

### **Common Issues**
1. **API Rate Limits**: Increase trade intervals
2. **Insufficient Balance**: Reduce position size
3. **Threading Issues**: Check system resources
4. **Volume Limits**: Adjust targets

### **Performance Optimization**
- **Network Latency**: Use faster RPC endpoints
- **Threading**: Adjust thread count based on system
- **Memory Usage**: Monitor system resources
- **Trade Frequency**: Balance speed vs stability

## 🎯 Next Steps

1. **Configure API Keys**: Set up .env file
2. **Test with Small Size**: Start with minimal position sizes
3. **Monitor Performance**: Watch bot behavior closely
4. **Scale Gradually**: Increase position sizes as confidence grows
5. **Coordinate Team**: Work with team for maximum multipliers

## 📊 Expected Results

### **Volume Generator**
- **Daily Volume**: $20M+
- **Daily Trades**: 1,000+
- **RH Points**: 40M+ daily
- **Success Rate**: 95%+

### **High-Frequency Bot**
- **Daily Volume**: $50M+
- **Daily Trades**: 5,000+
- **RH Points**: 100M+ daily
- **Success Rate**: 90%+

### **Combined Performance**
- **Total Volume**: $70M+ daily
- **Total Trades**: 6,000+ daily
- **Total RH Points**: 140M+ daily
- **Airdrop Value**: $350K+ at current rates

---

**⚠️ Disclaimer**: These bots are designed for airdrop farming. The goal is volume generation, not necessarily profit. The airdrop rewards should exceed any trading losses. Trading involves substantial risk. Use at your own risk and never trade with money you cannot afford to lose.
