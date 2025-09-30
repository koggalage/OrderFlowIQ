# SMC Signals - Smart Money Concepts Trading System

An automated trading system that detects Smart Money Concepts (SMC) patterns and generates trading signals with machine learning validation and advanced risk management.

## 📚 Documentation

For comprehensive information about this system, see:

- **[📖 Complete Documentation](README_COMPREHENSIVE.md)** - Full system guide with all features
- **[🔍 System Overview](SYSTEM_OVERVIEW.md)** - How it works and what it does (recommended start)  
- **[⚡ Quick Reference](QUICK_REFERENCE.md)** - Commands, configs, and troubleshooting

## ⭐ Key Features

- **Smart Money Concepts Detection**: BOS, CHoCH, Order Blocks, Fair Value Gaps
- **Enhanced Risk Management**: Pip-based SL/TP calculations with 2:1 risk-reward ratios  
- **Machine Learning Validation**: LightGBM model with 91% accuracy and realistic confidence scores
- **Real-time Dashboard**: Streamlit web interface with detailed signal analysis
- **Automated Processing**: Background scheduler with Telegram notifications
- **Professional Risk Metrics**: Symbol-specific pip values, breakeven rates, position sizing

## Quick Start

1. **Setup Environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

2. **Run the Application**
   ```bash
   streamlit run app/streamlit_app.py
   ```

3. **Optional: Train Model First**
   ```bash
   python -m smc_signals.cli.retrain --symbols EURUSD=X,GBPUSD=X,XAUUSD=X --timeframe 15m --lookback-days 365
   python -m smc_signals.cli.score --symbols EURUSD=X,GBPUSD=X,XAUUSD=X --timeframe 15m
   ```

## SMC Implementation

### Detected Patterns
- **Swings**: Fractal highs/lows using k-left/right periods
- **BOS (Break of Structure)**: Price closing beyond significant swing levels
- **CHoCH (Change of Character)**: Trend reversal confirmation via BOS sequence
- **Order Blocks**: Last opposite candle before displacement move
- **Liquidity Sweeps**: Equal highs/lows violations with subsequent reversal
- **Fair Value Gaps**: Inefficient price areas requiring fill
- **POI (Points of Interest)**: Confluence-scored order blocks

### Setup Rules

**LONG Setup:**
1. Liquidity sweep below equal lows
2. Bullish BOS confirmation
3. Valid bullish order block identification
4. Entry on return to OB with SL below OB low
5. TP at nearest opposing level or fixed R:R

**SHORT Setup:** Mirror rules for bearish bias

### Labeling Logic
- Horizon window: 24 bars (configurable)
- Success: Entry → TP reached before SL
- R-multiple calculation for performance tracking

## ML Model

- **Algorithm**: LightGBM Classifier with class balancing
- **Features**: Technical indicators, SMC states, session context, confluence factors
- **Calibration**: Isotonic regression for probability calibration
- **Validation**: Time-based walk-forward splits

### Key Metrics
- Precision@K (daily signals)
- Hit rate and average R-multiple
- Profit factor and maximum drawdown
- Sharpe ratio (daily returns)

## Configuration

Copy `.env.example` to `.env` and customize:

```env
SMC_SYMBOLS=EURUSD=X,GBPUSD=X,USDJPY=X,AUDUSD=X,NZDUSD=X,USDCAD=X,USDCHF=X,XAUUSD=X
SMC_TIMEFRAME=15m
SMC_LOOKBACK_DAYS=365
SMC_HORIZON_BARS=24
SMC_MIN_CONFIDENCE=0.65
SMC_DATA_DIR=./data
SMC_DB_PATH=./signals.db
SMC_TZ=Asia/Singapore
```

## Development

```bash
# Linting and type checking
make lint      # ruff check
make typecheck # mypy
make test      # pytest

# Data and training
make fetch     # download latest data
make retrain   # retrain model
make ui        # launch Streamlit
```

## File Structure

```
smc-signals/
├── smc_signals/           # Core package
│   ├── smc/              # SMC detection algorithms
│   ├── ml/               # Machine learning pipeline
│   ├── data/             # Data fetching and caching
│   ├── features/         # Feature engineering
│   ├── storage/          # Database management
│   ├── backtest/         # Backtesting framework
│   └── cli/              # Command-line tools
├── app/                  # Streamlit application
├── tests/                # Test suite
└── data/                 # Local data cache
```

## Risk Disclaimer

⚠️ **EDUCATIONAL PURPOSES ONLY** ⚠️

This software is for educational and research purposes only. It is not financial advice. Trading involves substantial risk of loss and is not suitable for all investors. Always:

- Test strategies thoroughly on paper/demo accounts
- Never risk more than you can afford to lose
- Consult qualified financial advisors
- Understand that past performance doesn't guarantee future results

The authors assume no responsibility for trading losses.

## License

MIT License - see LICENSE file for details.