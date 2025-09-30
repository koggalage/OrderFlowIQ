# SMC Signals - Automated Trading Signal System

This is a fully automated Smart Money Concepts (SMC) trading signal generation system with machine learning predictions and Telegram notifications.

## 🚀 Features

- **Automated Signal Generation**: Runs every 15 minutes (0, 15, 30, 45 minutes of each hour)
- **Smart Money Concepts Detection**: BOS, CHoCH, FVG, Order Blocks, Liquidity zones
- **Machine Learning Predictions**: LightGBM models with 3-year training data
- **Live Dashboard**: Real-time signal monitoring with auto-refresh
- **Telegram Notifications**: Instant signal alerts
- **Comprehensive Logging**: Full execution history and performance tracking

## 📊 Dashboard Features

### Live Dashboard
- Real-time signal display (auto-refreshes every 30 seconds)
- Today's signals table (most recent first)
- Signal metrics and statistics
- Next run countdown timer
- No filtering required - shows all relevant signals

### Settings Page
- Adjustable minimum confidence threshold
- Configuration overview
- Telegram integration status

### Logs Page
- Execution history with timestamps
- Performance metrics and charts
- Success/failure tracking
- Clear logs functionality

## 🛠️ Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env` and configure:
```bash
# Required for Telegram notifications
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Optional: Custom settings
SMC_LOOKBACK_DAYS=1095  # 3 years of data
```

### 3. Initialize Database
```bash
python -m smc_signals.storage.database
```

### 4. Train Initial Model
```bash
python retrain.py
```

## 🚀 Running the System

### Option 1: Automated Scheduler (Recommended)
Start the automated scheduler that runs every 15 minutes:
```bash
python start_scheduler.py
```

### Option 2: Dashboard Only
Run just the Streamlit dashboard:
```bash
streamlit run streamlit_app.py
```

### Option 3: Manual Signal Generation
Generate signals manually:
```bash
python score.py
```

## 📱 Dashboard Usage

1. **Start the dashboard**: `streamlit run streamlit_app.py`
2. **Start the scheduler**: Use the sidebar controls or run `python start_scheduler.py`
3. **Monitor signals**: The dashboard auto-refreshes every 30 seconds
4. **Adjust settings**: Use the Settings page to set minimum confidence threshold
5. **View logs**: Check the Logs page for execution history

## 🔧 System Components

### Scheduler (`smc_signals/scheduler/`)
- **APScheduler**: Cron-based scheduling at 0, 15, 30, 45 minutes
- **Lock Files**: Prevents multiple instances running simultaneously
- **Error Handling**: Comprehensive error catching and logging
- **JSON Logging**: Persistent execution logs

### Signal Generation Pipeline
1. **Data Fetch**: Downloads latest OHLCV data from yfinance
2. **SMC Detection**: Identifies market structure patterns
3. **Feature Engineering**: Creates ML-ready features
4. **ML Prediction**: Generates confidence scores
5. **Signal Storage**: Saves to SQLite database
6. **Notifications**: Sends Telegram alerts

### Dashboard (`streamlit_app.py`)
- **Multi-page**: Dashboard, Settings, Logs
- **Auto-refresh**: 30-second updates
- **Real-time metrics**: Live signal counting
- **Interactive charts**: Signal distribution and trends

## 🎯 Signal Types

- **BUY**: Bullish market structure signals
- **SELL**: Bearish market structure signals

## 📈 Supported Instruments

- **Forex**: EURUSD, GBPUSD, USDJPY, USDCAD, USDCHF, AUDUSD, NZDUSD
- **Commodities**: Gold (GC=F)

## 🔄 Automation Schedule

The system runs automatically at:
- **00:00, 00:15, 00:30, 00:45** (every hour)
- **Wall-clock aligned** for precise timing
- **Lock file protection** prevents overlapping runs
- **Timezone aware** (configurable in scheduler)

## 📋 Monitoring

### Dashboard Metrics
- Total signals today
- High confidence signals
- Average success rate
- Next run countdown

### Execution Logs
- Run timestamps and duration
- Signal generation counts
- Success/failure status
- Error messages and stack traces

## 🚨 Alerts

When Telegram is configured, you'll receive instant notifications for:
- New high-confidence signals
- Signal type (BUY/SELL)
- Symbol and confidence level
- Current market price

## 🛡️ Error Handling

- **Graceful failures**: System continues on individual errors
- **Comprehensive logging**: All errors logged with context
- **Lock file cleanup**: Automatic cleanup on shutdown
- **Database resilience**: Transaction-based updates

## 📊 Performance

- **3-year training data**: Uses 1095 days of historical data
- **Real-time processing**: < 60 seconds per execution
- **Efficient caching**: Parquet file caching for faster data access
- **Memory optimized**: Efficient DataFrame operations

## 🔧 Troubleshooting

### Scheduler Not Running
1. Check if `scheduler.lock` file exists
2. Look for error messages in logs
3. Verify all dependencies are installed
4. Check environment variables

### No Signals Generated
1. Verify market hours (signals only during trading hours)
2. Check model training status
3. Review confidence threshold settings
4. Check data availability for symbols

### Telegram Not Working
1. Verify `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`
2. Test bot permissions
3. Check network connectivity

## 📝 Development

### Adding New Symbols
1. Add to `config.py` symbols list
2. Ensure yfinance supports the symbol
3. Retrain model with new data

### Customizing Schedule
Modify the cron expression in `smc_signals/scheduler/scheduler.py`:
```python
scheduler.add_job(
    self.run_signal_generation,
    CronTrigger(minute="0,15,30,45"),  # Modify this line
    timezone=pytz.timezone('Asia/Singapore')
)
```

### Adjusting Confidence Thresholds
Use the Settings page in the dashboard or modify `settings.json`:
```json
{
  "min_confidence": 0.6
}
```

## 📄 License

This project is for educational and research purposes.