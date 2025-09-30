# SMC Signals - Smart Money Concepts Trading System

A comprehensive automated trading system that detects Smart Money Concepts (SMC) patterns in financial markets and generates trading signals with advanced risk management capabilities.

## 📋 Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Core Features](#core-features)
- [SMC Pattern Detection](#smc-pattern-detection)
- [Risk Management System](#risk-management-system)
- [Machine Learning Pipeline](#machine-learning-pipeline)
- [Dashboard & Monitoring](#dashboard--monitoring)
- [Installation & Setup](#installation--setup)
- [Usage Guide](#usage-guide)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Development](#development)

## 🔍 Overview

The SMC Signals system is an advanced trading platform that:

1. **Analyzes market data** using Smart Money Concepts (SMC) methodology
2. **Detects trading patterns** such as Break of Structure (BOS), Change of Character (CHoCH), Order Blocks, and Fair Value Gaps
3. **Generates trading signals** with precise entry, stop-loss, and take-profit levels
4. **Calculates risk metrics** including pip-based SL/TP values and risk-reward ratios
5. **Uses machine learning** to predict signal success probability
6. **Provides real-time monitoring** through a web dashboard
7. **Sends notifications** via Telegram for immediate alerts

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Sources  │    │  Pattern Engine │    │  ML Prediction  │
│                 │    │                 │    │                 │
│ • Yahoo Finance │────│ • Swing Points  │────│ • LightGBM      │
│ • Real-time     │    │ • BOS/CHoCH     │    │ • Calibration   │
│ • Historical    │    │ • Order Blocks  │    │ • Feature Eng.  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Risk Management │    │    Database     │    │   Dashboard     │
│                 │    │                 │    │                 │
│ • Pip Calc.     │────│ • SQLite        │────│ • Streamlit     │
│ • SL/TP Levels  │    │ • Signal Store  │    │ • Real-time     │
│ • Risk Ratios   │    │ • Model Runs    │    │ • Interactive   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │  Notifications  │
                    │                 │
                    │ • Telegram Bot  │
                    │ • Real-time     │
                    │ • Configurable  │
                    └─────────────────┘
```

## ⭐ Core Features

### 1. **Smart Money Concepts Detection**
- **Swing Points**: Identifies significant highs and lows
- **Break of Structure (BOS)**: Detects trend continuation signals
- **Change of Character (CHoCH)**: Identifies trend reversal points
- **Order Blocks**: Finds institutional supply/demand zones
- **Fair Value Gaps (FVG)**: Locates imbalance areas
- **Liquidity Sweeps**: Detects stop-loss hunting patterns

### 2. **Advanced Risk Management**
- **Symbol-specific pip calculations** for accurate risk measurement
- **Dynamic SL/TP positioning** based on market structure
- **Risk-reward ratio optimization** (default 1:2)
- **Position sizing recommendations**
- **Breakeven win rate calculations**

### 3. **Machine Learning Integration**
- **LightGBM classification model** for signal quality prediction
- **61 sophisticated features** derived from SMC patterns
- **Probability calibration** for realistic confidence scores
- **Continuous model retraining** with recent market data
- **Hyperparameter optimization** via Optuna

### 4. **Real-time Monitoring**
- **Web-based dashboard** with interactive charts
- **Live signal updates** with detailed analysis
- **Performance tracking** and statistics
- **Mobile-responsive design**

## 🔎 SMC Pattern Detection

### Swing Points Detection
```python
# Identifies significant market turning points
swing_highs, swing_lows = find_swings(data, k=3)
```
- Uses configurable lookback period (k=3 default)
- Filters noise to focus on meaningful price movements
- Foundation for all other SMC pattern detection

### Break of Structure (BOS)
```python
# Detects trend continuation patterns
bos_events = detect_bos(data, swing_highs, swing_lows)
```
- Identifies when price breaks previous swing levels
- Confirms trend direction continuation
- Provides entry signals in trending markets

### Change of Character (CHoCH)
```python
# Detects trend reversal patterns
choch_events = detect_choch(data, bos_events, swing_highs, swing_lows)
```
- Identifies potential trend reversals
- Based on market structure shifts
- Higher probability reversal signals

### Order Blocks
```python
# Finds institutional supply/demand zones
order_blocks = find_order_blocks(data, bos_events, swing_highs, swing_lows)
```
- Identifies where institutions likely placed large orders
- Key support/resistance levels
- High-probability reversal/continuation zones

## 💰 Risk Management System

### Pip Value Calculation
The system uses symbol-specific pip values for accurate risk measurement:

```python
# Major FX pairs (EUR/USD, GBP/USD, etc.)
pip_value = 0.0001  # 4 decimal places

# JPY pairs (USD/JPY, EUR/JPY, etc.)  
pip_value = 0.01    # 2 decimal places

# Gold (XAU/USD)
pip_value = 0.1     # Gold-specific

# Crypto pairs
pip_value = 0.01    # Standard crypto pip
```

### Stop Loss Calculation
```python
def enhanced_long_stop_loss(entry_price, swing_lows, symbol):
    """Calculate optimal stop loss for long positions"""
    # Find recent swing low
    recent_low = min(swing_lows[-3:])  # Last 3 swing lows
    
    # Add buffer based on volatility
    pip_value = get_pip_value(symbol)
    buffer = 5 * pip_value  # 5 pip buffer
    
    stop_loss = recent_low - buffer
    return stop_loss
```

### Take Profit Calculation
```python
def enhanced_long_take_profit(entry_price, stop_loss, symbol, risk_reward=2.0):
    """Calculate take profit based on risk-reward ratio"""
    risk_amount = abs(entry_price - stop_loss)
    reward_amount = risk_amount * risk_reward
    take_profit = entry_price + reward_amount
    return take_profit
```

### Risk Metrics
The system calculates comprehensive risk metrics for each signal:

- **SL Pips**: Stop loss distance in pips
- **TP Pips**: Take profit distance in pips  
- **Risk-Reward Ratio**: Reward/Risk ratio (target: 2:1)
- **Risk Percentage**: Position risk as % of account
- **Breakeven Win Rate**: Minimum win rate needed to breakeven

## 🤖 Machine Learning Pipeline

### Feature Engineering
The system generates 61 sophisticated features from SMC patterns:

#### Price Action Features (12)
- Returns, volatility, price position relative to levels
- High/low ratios, volume indicators

#### Technical Indicators (15)
- RSI, MACD, Bollinger Bands, moving averages
- Momentum oscillators, trend indicators

#### SMC-Specific Features (34)
- BOS/CHoCH pattern counts and characteristics
- Order block properties (size, age, validation)
- Fair value gap metrics
- Liquidity sweep indicators
- Market structure analysis

### Model Training Process
```python
# 1. Data Collection
data = collect_historical_data(symbols, lookback_days=365)

# 2. Pattern Detection  
setups = detect_smc_patterns(data)

# 3. Feature Generation
features = create_features(data, setups)

# 4. Label Creation
labels = create_labels(setups, outcomes)

# 5. Model Training
model = train_lightgbm_model(features, labels)

# 6. Calibration
calibrator = calibrate_probabilities(model, validation_data)
```

### Model Performance
- **Validation Accuracy**: ~91%
- **F1 Score**: ~91%
- **Calibrated Probabilities**: Realistic confidence scores
- **Feature Importance**: Tracks which patterns matter most

## 📊 Dashboard & Monitoring

### Main Dashboard Features
1. **Signal Overview Table**
   - Symbol, direction, confidence, entry price
   - SL/TP pips, risk-reward ratio
   - Entry reasons and market context

2. **Detailed Signal Analysis**
   - Expandable sections for each signal
   - Pattern detection details
   - Risk management breakdown
   - ML model confidence explanation

3. **Performance Statistics**
   - Win rate tracking
   - Average risk-reward ratios
   - Confidence distribution
   - Symbol-wise performance

4. **Model Information**
   - Current model version
   - Training date and samples
   - Feature importance
   - Retraining status

### Real-time Updates
- Automatic signal generation every hour
- Live database updates
- Immediate dashboard refresh
- Telegram notifications for new signals

## 🚀 Installation & Setup

### Prerequisites
```bash
# Python 3.8+ required
python --version

# Required system packages
pip install -r requirements.txt
```

### Installation Steps
```bash
# 1. Clone repository
git clone <repository-url>
cd smc-signals

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize database
python migrate_db.py

# 4. Verify setup
python verify_setup.py

# 5. Optional: Configure Telegram
python setup_telegram.py
```

### Environment Configuration
Create `.env` file with:
```env
# Telegram Bot (Optional)
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Database
DATABASE_PATH=signals.db

# Data Sources
YAHOO_FINANCE_TIMEOUT=30
```

## 📖 Usage Guide

### Generate Signals
```bash
# Generate signals for all symbols
python score.py

# Generate with specific confidence threshold
python score.py --min-confidence 60

# Save signals to database
python score.py --save-to-db

# Generate for specific symbols
python score.py --symbols EURUSD GBPUSD USDJPY
```

### Start Dashboard
```bash
# Start web dashboard
streamlit run streamlit_app.py

# Access at: http://localhost:8501
```

### Automated Scheduling
```bash
# Start automated signal generation
python scheduler_service.py start

# Stop scheduler
python scheduler_service.py stop

# Check status
python scheduler_service.py status
```

### Model Retraining
```bash
# Retrain with recent data
python retrain.py --lookback-days 180

# Advanced retraining
python retrain.py --lookback-days 365 --n-trials 50 --model-type lightgbm
```

## ⚙️ Configuration

### Symbol Configuration
Edit `smc_signals/config.py`:
```python
SYMBOLS = [
    'EURUSD=X', 'GBPUSD=X', 'USDJPY=X',  # Major FX
    'AUDUSD=X', 'NZDUSD=X', 'USDCAD=X',  # Minor FX  
    'USDCHF=X',                          # CHF pairs
    'GC=F'                               # Gold
]

TIMEFRAME = '1h'  # Data timeframe
SWING_K = 3       # Swing detection sensitivity
```

### Risk Management Settings
```python
# Default risk parameters
DEFAULT_RISK_REWARD = 2.0    # 1:2 risk-reward
DEFAULT_BUFFER_PIPS = 5      # Stop loss buffer
MIN_CONFIDENCE = 65.0        # Minimum signal confidence
MAX_SIGNALS_PER_RUN = 10     # Signal limit per run
```

### Notification Settings
```python
# Telegram configuration
TELEGRAM_ENABLED = True
TELEGRAM_BOT_TOKEN = "your_token"
TELEGRAM_CHAT_ID = "your_chat_id"
NOTIFICATION_COOLDOWN = 300  # 5 minutes between notifications
```

## 📚 API Reference

### Core Classes

#### `SmcSetup`
Represents a complete trading setup with all SMC analysis:
```python
@dataclass
class SmcSetup:
    symbol: str
    direction: str          # 'LONG' or 'SHORT'
    entry_price: float
    stop_loss: float
    take_profit: float
    sl_pips: float          # Stop loss in pips
    tp_pips: float          # Take profit in pips
    risk_reward: float      # Risk-reward ratio
    confidence: float       # ML model confidence
    setup_type: str         # Pattern type
    entry_reason: str       # Why to enter
    sl_reason: str          # Stop loss justification
    tp_reason: str          # Take profit justification
```

#### Key Functions

##### `generate_signals(symbols, lookback_days=30)`
Main signal generation function:
```python
signals = generate_signals(
    symbols=['EURUSD=X', 'GBPUSD=X'],
    lookback_days=30,
    min_confidence=65.0,
    save_to_db=True
)
```

##### `calculate_risk_metrics(entry, stop_loss, take_profit, symbol)`
Calculate comprehensive risk metrics:
```python
metrics = calculate_risk_metrics(
    entry_price=1.0500,
    stop_loss=1.0470,
    take_profit=1.0560,
    symbol='EURUSD=X'
)
# Returns: sl_pips, tp_pips, risk_reward, etc.
```

##### `retrain_model(lookback_days=180, n_trials=20)`
Retrain the ML model with recent data:
```python
model_version = retrain_model(
    lookback_days=365,
    n_trials=50,
    min_samples=100
)
```

## 🛠️ Development

### Project Structure
```
smc-signals/
├── smc_signals/           # Main package
│   ├── cli/              # Command-line interfaces
│   ├── smc/              # SMC pattern detection
│   ├── ml/               # Machine learning
│   ├── features/         # Feature engineering
│   ├── storage/          # Database operations
│   ├── notifications/    # Telegram integration
│   └── data/             # Data fetching/caching
├── models/               # Trained ML models
├── data/                 # Cached market data
├── tests/                # Unit tests
├── streamlit_app.py      # Web dashboard
├── score.py              # Signal generation
├── retrain.py            # Model retraining
└── requirements.txt      # Dependencies
```

### Adding New Patterns
1. Create pattern detection function in `smc_signals/smc/`
2. Add feature extraction in `smc_signals/features/`
3. Update setup composition in `smc_signals/smc/compose.py`
4. Test with existing pipeline

### Contributing
1. Fork the repository
2. Create feature branch
3. Add tests for new functionality  
4. Submit pull request

### Testing
```bash
# Run all tests
python -m pytest tests/

# Run specific test module
python -m pytest tests/test_smc_patterns.py

# Test with coverage
python -m pytest --cov=smc_signals tests/
```

## 📈 Performance & Optimization

### Signal Quality Metrics
- **Confidence Scores**: 30-90% range (realistic ML predictions)
- **Risk-Reward Ratios**: Consistently 2:1 or better
- **Signal Frequency**: 5-15 signals per day across all symbols
- **Pip Accuracy**: Symbol-specific calculations for precise risk management

### System Performance
- **Signal Generation**: ~30 seconds for all 8 symbols
- **Memory Usage**: ~100MB typical operation
- **Database Size**: ~10MB per month of signals
- **Dashboard Load Time**: <3 seconds

### Optimization Tips
1. **Caching**: Market data cached for 1 hour
2. **Batch Processing**: Process multiple symbols together
3. **Feature Reuse**: Cache feature calculations
4. **Model Loading**: Load models once, reuse for predictions

## ⚠️ Risk Disclaimers

1. **Trading Risk**: All trading involves risk of loss
2. **No Guarantees**: Past performance doesn't guarantee future results  
3. **Educational Purpose**: System designed for learning and research
4. **Due Diligence**: Always verify signals before trading
5. **Position Sizing**: Never risk more than you can afford to lose

## 🔧 Troubleshooting

### Common Issues

#### "No signals above confidence threshold"
- **Solution**: Lower confidence threshold or retrain model
- **Command**: `python score.py --min-confidence 30`

#### "Model feature mismatch"
- **Solution**: Retrain model with current feature set
- **Command**: `python retrain.py --force`

#### "Database connection error"
- **Solution**: Initialize database
- **Command**: `python migrate_db.py`

#### "Telegram notifications not working"
- **Solution**: Check bot token and chat ID
- **Command**: `python setup_telegram.py`

### Debug Mode
Enable detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📞 Support

For questions, issues, or contributions:
1. Check existing documentation
2. Search closed issues
3. Create detailed issue report
4. Include system information and logs

---

**Last Updated**: September 30, 2025  
**Version**: 2.1.0  
**Author**: SMC Signals Development Team