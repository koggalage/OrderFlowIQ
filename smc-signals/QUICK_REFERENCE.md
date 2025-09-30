# SMC Signals - Quick Reference Guide

## 🚀 Quick Start Commands

### Essential Operations
```bash
# Generate signals now
python score.py

# Start web dashboard  
streamlit run streamlit_app.py

# Start automated scheduler
python scheduler_service.py start

# Retrain ML model
python retrain.py --lookback-days 180
```

## 📊 Signal Structure

Every signal contains these key components:

```python
Signal = {
    'symbol': 'EURUSD=X',           # Trading instrument
    'direction': 'LONG',            # LONG (buy) or SHORT (sell)
    'entry_price': 1.0500,          # Exact entry level
    'stop_loss': 1.0470,            # Risk management exit
    'take_profit': 1.0560,          # Profit target
    'sl_pips': 30.0,                # Stop loss in pips
    'tp_pips': 60.0,                # Take profit in pips  
    'risk_reward': 2.0,             # Reward/Risk ratio
    'confidence': 68.5,             # ML model confidence %
    'setup_type': 'BOS_LONG',       # SMC pattern type
    'entry_reason': 'Bullish BOS',  # Why to enter
    'sl_reason': '30.0 pip SL',     # Stop loss logic
    'tp_reason': '60.0 pip TP'      # Take profit logic
}
```

## 🎯 SMC Pattern Types

| Pattern | Description | Signal Type |
|---------|-------------|-------------|
| **BOS** | Break of Structure - trend continuation | Trend following |
| **CHoCH** | Change of Character - trend reversal | Reversal |
| **Order Block** | Institutional supply/demand zone | Support/Resistance |
| **FVG** | Fair Value Gap - price imbalance | Gap fill |
| **Liquidity Sweep** | Stop loss hunting pattern | Reversal after sweep |

## 💰 Risk Management Rules

### Pip Values by Symbol
```python
PIP_VALUES = {
    'EURUSD=X': 0.0001,    # 4 decimal places
    'GBPUSD=X': 0.0001,    # 4 decimal places  
    'USDJPY=X': 0.01,      # 2 decimal places
    'AUDUSD=X': 0.0001,    # 4 decimal places
    'NZDUSD=X': 0.0001,    # 4 decimal places
    'USDCAD=X': 0.0001,    # 4 decimal places
    'USDCHF=X': 0.0001,    # 4 decimal places
    'GC=F': 0.1            # Gold special case
}
```

### Standard Risk Parameters
- **Risk-Reward Ratio**: 2:1 (risk 30 pips to make 60 pips)
- **Stop Loss Buffer**: 5 pips beyond swing levels
- **Position Size**: 1-2% account risk per trade
- **Maximum Signals**: 10 per session

## 🤖 Machine Learning Features

### Model Specifications
- **Algorithm**: LightGBM Classifier
- **Features**: 61 SMC-derived indicators
- **Training Data**: 365 days lookback
- **Validation Split**: 20% holdout
- **Performance**: ~91% accuracy

### Feature Categories
1. **Price Action** (12 features): Returns, volatility, price position
2. **Technical Indicators** (15 features): RSI, MACD, Bollinger Bands
3. **SMC Patterns** (34 features): BOS/CHoCH counts, Order Block metrics

### Confidence Interpretation
- **90%+**: Exceptional setup (rare)
- **75-89%**: Strong signal (trade with larger size)
- **65-74%**: Good signal (standard position)
- **50-64%**: Marginal signal (smaller position)
- **<50%**: Weak signal (avoid or paper trade)

## 📱 Dashboard Features

### Main Views
1. **Signals Table**: Active signals with key metrics
2. **Signal Details**: Expandable analysis for each signal
3. **Performance Stats**: Win rates and system metrics
4. **Model Info**: Current ML model status

### Key Metrics Displayed
- **SL Pips**: Stop loss distance in pips
- **TP Pips**: Take profit distance in pips
- **R:R**: Risk-reward ratio
- **Confidence**: ML model probability
- **Age**: Time since signal generated

## 🔧 Configuration Files

### Main Config (`smc_signals/config.py`)
```python
# Trading symbols
SYMBOLS = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', ...]

# Analysis parameters  
TIMEFRAME = '1h'              # Data timeframe
SWING_K = 3                   # Swing detection sensitivity
MIN_CONFIDENCE = 65.0         # Signal threshold
DEFAULT_RISK_REWARD = 2.0     # Target R:R ratio
```

### Environment Variables (`.env`)
```env
# Optional Telegram notifications
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Database
DATABASE_PATH=signals.db

# Logging
LOG_LEVEL=INFO
```

## 📊 Database Schema

### Signals Table
```sql
CREATE TABLE signals (
    id INTEGER PRIMARY KEY,
    symbol TEXT NOT NULL,
    direction TEXT NOT NULL,
    setup_type TEXT,
    entry_price REAL,
    stop_loss REAL,
    take_profit REAL,
    risk_reward REAL,
    confidence REAL,
    sl_pips REAL,                -- NEW: Stop loss in pips
    tp_pips REAL,                -- NEW: Take profit in pips  
    breakeven_win_rate REAL,     -- NEW: Breakeven percentage
    risk_percentage REAL,        -- NEW: Risk as % of account
    reward_percentage REAL,      -- NEW: Reward as % of account
    entry_reason TEXT,           -- NEW: Entry justification
    sl_reason TEXT,              -- NEW: SL justification
    tp_reason TEXT,              -- NEW: TP justification
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🚨 Common Issues & Solutions

### "No signals above confidence threshold"
```bash
# Lower threshold temporarily
python score.py --min-confidence 30

# Or retrain model with recent data
python retrain.py --force
```

### "Feature mismatch error"  
```bash
# Retrain model to match current features
python retrain.py --lookback-days 365 --force
```

### "Database locked error"
```bash
# Stop scheduler first
python scheduler_service.py stop

# Then run operation
python score.py

# Restart scheduler
python scheduler_service.py start
```

### "Telegram notifications not working"
```bash
# Setup/test Telegram configuration
python setup_telegram.py
```

## 📈 Performance Monitoring

### Key Metrics to Track
1. **Signal Quality**
   - Average confidence scores
   - Risk-reward ratio consistency
   - Signal frequency per day

2. **System Health**
   - Model prediction accuracy
   - Data fetch success rate
   - Dashboard response time

3. **Trading Performance**
   - Win rate over time
   - Average pips per signal
   - Drawdown periods

### Log Locations
```
smc-signals/
├── smc_signals.log          # Main application log
├── scheduler.log            # Automated scheduler log
├── error.log                # Error tracking
└── performance.log          # Performance metrics
```

## 🔄 Maintenance Tasks

### Daily
- Check dashboard for new signals
- Monitor system logs for errors
- Verify Telegram notifications working

### Weekly  
- Review signal performance vs. reality
- Check disk space usage
- Update market data cache

### Monthly
- Retrain ML model with recent data
- Archive old signals (>30 days)
- Review and adjust risk parameters
- Update system dependencies

### Model Retraining Schedule
```bash
# Conservative: Monthly retraining
python retrain.py --lookback-days 180

# Aggressive: Weekly retraining  
python retrain.py --lookback-days 90

# Custom: Specific parameters
python retrain.py --lookback-days 365 --n-trials 50 --min-samples 100
```

## 🎛️ Advanced Usage

### Custom Signal Generation
```python
from smc_signals.cli.score import generate_signals

# Generate for specific symbols only
signals = generate_signals(
    symbols=['EURUSD=X', 'GBPUSD=X'],
    min_confidence=70.0,
    lookback_days=30
)
```

### Direct Database Access
```python
from smc_signals.storage.database import DatabaseManager

db = DatabaseManager()
recent_signals = db.get_recent_signals(limit=10)
```

### Custom Risk Calculations
```python
from smc_signals.smc.risk_management import calculate_risk_metrics

metrics = calculate_risk_metrics(
    entry_price=1.0500,
    stop_loss=1.0470, 
    take_profit=1.0560,
    symbol='EURUSD=X'
)
```

## 📞 Support Resources

### Documentation
- `README_COMPREHENSIVE.md` - Full system documentation
- `SYSTEM_OVERVIEW.md` - Technical overview  
- `API_REFERENCE.md` - Developer API guide

### Debug Commands
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Test individual components
python test_db.py              # Database connectivity
python test_model_debug.py     # Model functionality  
python verify_setup.py         # System verification
```

### Getting Help
1. Check this quick reference first
2. Review comprehensive documentation
3. Enable debug logging to identify issues
4. Check system logs for error details
5. Test individual components

---

**Quick Reference Version**: 2.1.0  
**Last Updated**: September 30, 2025  
**Compatibility**: Python 3.8+, All major operating systems