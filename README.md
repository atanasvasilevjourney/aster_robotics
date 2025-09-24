# Aster Exchange Trading Bot - MM02 Liquidation Hunter

## Overview
This is an automated trading bot designed for Aster Exchange that implements a liquidation hunting strategy based on the Hyperliquid MM02 approach. The bot monitors liquidation events and attempts to profit from market movements following large liquidations.

## Features
- **Liquidation Monitoring**: Tracks real-time liquidation data from Moon Dev API
- **Market Analysis**: Analyzes orderbook imbalance and price action
- **Position Management**: Automated entry/exit with profit per minute (PPM) tracking
- **Risk Management**: Configurable stop-loss and take-profit levels
- **Position Tracking**: Comprehensive logging and statistics
- **Scheduled Execution**: Automated bot cycles and market analysis

## Required Files
To run the MM02 bot on Aster Exchange, you need these 4 core files:
1. **`mm_02_aster.py`** - Main bot with liquidation hunting logic
2. **`aster_api.py`** - Aster Exchange API wrapper
3. **`aster_funcs.py`** - Helper functions for trading operations
4. **`api.py`** - MoonDevAPI for real liquidation data

## Environment Setup
Create a `.env` file with your API keys:
```
ASTER_API_KEY=your_aster_api_key
ASTER_API_SECRET=your_aster_api_secret
MOONDEV_API_KEY=your_moondev_api_key
```

## Install Dependencies
```bash
pip install -r requirements.txt
```

## Run the Bot
```bash
python mm_02_aster.py
```

## Configuration
Default settings in `mm_02_aster.py`:
- **Symbol**: SOLUSDT (configurable)
- **Leverage**: 5x
- **Position Size**: $10 USD
- **Liquidation Lookback**: 5 minutes
- **Take Profit**: 1%
- **Stop Loss**: -6%
- **PPM Target**: 0.2%/min
- **PPM Stop**: -1.0%/min

## Strategy Logic
1. **Market Analysis**: Analyzes orderbook imbalance across multiple tokens
2. **Liquidation Detection**: Monitors for liquidations exceeding threshold
3. **Entry Signal**: Enters position when liquidation amount exceeds trigger
4. **Position Management**: Uses PPM metrics and traditional TP/SL
5. **Risk Control**: Multiple exit conditions to protect capital

## Data Storage
- Position history is stored in `data/position_history.csv`
- Comprehensive statistics and performance tracking
- Real-time position monitoring and logging

## Safety Features
- Account balance checking before trades
- Position size adjustment for low balances
- Emergency kill switch functionality
- Comprehensive error handling and logging

## Disclaimer
This bot is for educational purposes only. Trading cryptocurrencies involves substantial risk of loss. Use at your own risk and never trade with money you cannot afford to lose.
