# DAY Trading Quick Reference Guide

## 🚀 Quick Start

### Generate DAY Signals
```python
from smc_signals.day.generator import DaySignalGenerator
from smc_signals.config import Settings

config = Settings()
generator = DaySignalGenerator(config)
# Default symbols include GC=F (Gold) and BZ=F (Brent Oil) for commodities coverage
signals = generator.generate_signals(min_confidence=0.70)
```

### Test DAY Module
```bash
cd smc-signals
python test_day_module.py
```

---

## 📊 Instrument Coverage

### Forex Pairs (7)
- **Major Pairs:** EURUSD, GBPUSD, USDJPY, USDCHF
- **Commodity Pairs:** AUDUSD, USDCAD, NZDUSD
- **Pip Value:** 0.0001 (0.01 for JPY pairs)

### Commodities (2)
- **Gold Futures (GC=F):** Precious metals exposure
  - Pip Value: 0.10 (10 pips = $1.00 movement)
  - Session: 24-hour trading
  - Volatility: Medium-High

- **Brent Crude Oil (BZ=F):** Energy sector exposure  
  - Pip Value: 1.00 (1 pip = $1.00 movement)
  - Session: 24-hour trading
  - Volatility: High

---

### Classic Patterns

| Pattern | Timeframe | Trigger | Target | Stop |
|---------|-----------|---------|--------|------|
| **Double Top** | 4H formation, 1H execution | Break below neckline | Pattern height projected down | Above higher peak |
| **Double Bottom** | 4H formation, 1H execution | Break above neckline | Pattern height projected up | Below lower trough |
| **Head & Shoulders** | 4H formation, 1H execution | Break below neckline | Head-to-neckline distance | Above head |
| **Inverse H&S** | 4H formation, 1H execution | Break above neckline | Head-to-neckline distance | Below head |
| **Ascending Triangle** | 4H formation, 1H execution | Break above resistance | Triangle height | Below support trend |
| **Rising Wedge** | 4H formation, 1H execution | Break below support | Wedge height | Above resistance |
| **Falling Wedge** | 4H formation, 1H execution | Break above resistance | Wedge height | Below support |
| **Bullish Flag** | 4H formation, 1H execution | Break above flag high | Flagpole height | Below flag low |
| **Bearish Flag** | 4H formation, 1H execution | Break below flag low | Flagpole height | Above flag high |

### SMC Patterns

| Pattern | Description | Entry | Stop | Target |
|---------|-------------|-------|------|--------|
| **Bullish BOS** | Break above 4H swing high with 1H confirmation | Current price | Recent swing low | 2R from entry |
| **Bearish BOS** | Break below 4H swing low with 1H confirmation | Current price | Recent swing high | 2R from entry |
| **Order Block Retest** | Price returns to institutional candle zone | Retest level | Opposite end of block | 2R from entry |
| **Bullish FVG** | Price retests gap between candle[i-2].high and candle[i].low | Gap retest | Below gap | 2R from entry |
| **Bearish FVG** | Price retests gap between candle[i].high and candle[i-2].low | Gap retest | Above gap | 2R from entry |
| **Trendline Break** | Multi-point trendline penetration with follow-through | Break level | Opposite structure | 2R from entry |

---

## ⚙️ Configuration Quick Reference

### Environment Variables (.env)
```bash
# DAY Bot Configuration
SMC_TELEGRAM_DAY_BOT_TOKEN=8405876922:AAENHb9ESc3gKoacNUsN5f-Mmx6104Ze4HE
SMC_TELEGRAM_DAY_RECIPIENTS=-4725067417

# Performance Settings
DAY_MIN_CONFIDENCE=70
DAY_MIN_RR_RATIO=1.5
DAY_SIGNAL_VALIDITY_HOURS=6
```

### Key Parameters
```python
# Data Requirements
4H_BARS_NEEDED = 84   # 14 days of 4H data
1H_BARS_NEEDED = 168  # 7 days of 1H data

# Risk Management
MIN_RR_RATIO = 1.5    # Minimum risk/reward
TARGET_RR_RATIO = 2.0 # Preferred risk/reward
MAX_RISK_PERCENT = 2.0 # Maximum position size

# Confluence Scoring
BASE_SCORE = 0.4      # 40% base confidence
FACTOR_WEIGHT = 0.15  # 15% per confluence factor
MAX_SCORE = 1.0       # 100% maximum confidence

# Scheduling
EXECUTION_FREQUENCY = "0 * * * *"  # Every hour at minute 0
SIGNAL_VALIDITY = 6   # Hours until signal expires
```

---

## 🔧 Technical Indicators Used

### Trend Indicators
- **SMA 20/50:** Trend direction and momentum
- **EMA 20:** Responsive trend following
- **Moving Average Confluence:** Multiple MA alignment

### Volatility Indicators
- **ATR (14):** Average True Range for stop placement
- **True Range:** Single-period volatility measurement

### Momentum Indicators
- **RSI (14):** Relative Strength Index for oversold/overbought
- **Price Momentum:** Multi-period price change analysis

### Support/Resistance
- **Dynamic S/R:** Rolling period highs/lows
- **Swing Highs/Lows:** Multi-candle extremes
- **Trendline Calculations:** Linear regression-based

---

## 🎯 Confluence Factor Cheat Sheet

### Pattern Confluence
```python
confluence_factors = [
    # Primary Pattern
    'double_top_4h', 'double_bottom_4h',
    'head_shoulders_4h', 'inv_head_shoulders_4h',
    'ascending_triangle_4h', 'descending_triangle_4h',
    'rising_wedge_4h', 'falling_wedge_4h',
    'bullish_flag_4h', 'bearish_flag_4h',
    
    # SMC Factors
    'bos_4h_bullish', 'bos_4h_bearish',
    'order_block_retest_4h', 'fvg_retest_4h',
    'liquidity_sweep_4h', 'institutional_candle',
    
    # Technical Confirmation
    'neckline_break', 'resistance_break', 'support_break',
    'trendline_break_4h', 'consolidation_break',
    'swing_high_break', 'swing_low_break',
    
    # Trend Alignment
    'above_ma20', 'below_ma20',
    'above_4h_ma20', 'below_4h_ma20',
    
    # Momentum Support
    'rsi_overbought', 'rsi_oversold',
    'rsi_bullish', 'rsi_bearish',
    '1h_momentum', 'price_inefficiency'
]
```

### Scoring Examples
```python
# High Quality Signal (85% confidence)
signal_high = {
    'confluence_factors': [
        'double_bottom_4h',    # Primary pattern (40% base)
        'neckline_break',      # +15% = 55%
        'above_ma20',          # +15% = 70%
        'rsi_bullish',         # +15% = 85%
        '1h_momentum'          # +15% = 100% (capped at 100%)
    ],
    'confluence_score': 0.85
}

# Medium Quality Signal (70% confidence)
signal_medium = {
    'confluence_factors': [
        'ascending_triangle_4h',  # Primary pattern (40% base)
        'resistance_break',       # +15% = 55%
        'above_4h_ma20'          # +15% = 70%
    ],
    'confluence_score': 0.70
}
```

---

## 🛠️ Debugging Commands

### Check Signal Generation
```python
# Basic signal generation test
from smc_signals.day.generator import DaySignalGenerator
from smc_signals.config import Settings

config = Settings()
generator = DaySignalGenerator(config)
signals = generator.generate_signals(min_confidence=0.60)  # Lower threshold for testing

print(f"Generated {len(signals)} signals")
for signal in signals:
    print(f"{signal['symbol']}: {signal['direction']} @ {signal['confidence']:.1f}% confidence")
```

### Validate R:R Ratios
```python
# Test risk management validation
from smc_signals.day.patterns import DayPatternDetector

detector = DayPatternDetector()

# Test valid signal
valid_signal = detector._create_signal_dict(
    symbol='EURUSD=X',
    direction='LONG',
    entry=1.1000,
    stop_loss=1.0950,    # 50 pips risk
    take_profit=1.1075,  # 75 pips reward (1.5R)
    pattern='test',
    confluence_factors=['test_factor'],
    reasoning='Test signal'
)

print(f"Valid signal created: {valid_signal is not None}")
if valid_signal:
    print(f"R:R Ratio: {valid_signal['risk_reward']}")
```

### Check Database Signals
```python
# Query DAY signals from database
import sqlite3

conn = sqlite3.connect('signals.db')
cursor = conn.cursor()

# Get recent DAY signals
cursor.execute("""
    SELECT symbol, direction, confidence, risk_reward, generated_at
    FROM signals 
    WHERE signal_type = 'DAY' 
    ORDER BY generated_at DESC 
    LIMIT 10
""")

signals = cursor.fetchall()
print(f"Recent DAY signals: {len(signals)}")
for signal in signals:
    print(f"{signal[0]}: {signal[1]} @ {signal[2]:.1f}% (R:R {signal[3]:.1f})")
```

### Test Scheduler
```python
# Manual scheduler execution
from smc_signals.scheduler.scheduler import run_day_signal_generation

try:
    run_day_signal_generation()
    print("DAY signal generation executed successfully")
except Exception as e:
    print(f"Error: {e}")
```

---

## 📱 Telegram Message Format

### DAY Signal Notification
```
🧡 DAY TRADING SIGNALS 🧡
📅 2025-10-01 14:00
⏱️ Timeframe: 1H (4H Context)

#1 USDJPY=X
🎯 SHORT
📈 Entry: 149.245
🛑 SL: 149.545
🎖️ TP: 148.645
⚖️ R:R: 2.0
🎨 Pattern: double_top
⭐ Confidence: 85.5%
🔗 Confluence: 4 factors
⏰ Valid until: 20:00
```

---

## 🚨 Common Error Solutions

### "No signals generated"
```python
# Lower confidence threshold temporarily
signals = generator.generate_signals(min_confidence=0.50)

# Check data availability
data_4h = generator._load_day_data('EURUSD=X', '4h')
print(f"4H data length: {len(data_4h) if data_4h else 0}")
```

### "Invalid R:R ratio"
```python
# Check signal validation logic
if direction == 'LONG':
    assert stop_loss < entry < take_profit
elif direction == 'SHORT':
    assert stop_loss > entry > take_profit
```

### "Scheduler not running"
```python
# Check if scheduler job exists
from smc_signals.scheduler.scheduler import scheduler
job = scheduler.get_job('day_signals')
print(f"DAY job exists: {job is not None}")
```

### "Telegram not working"
```python
# Verify bot configuration
from smc_signals.config import Settings
config = Settings()
print(f"Bot token configured: {config.telegram_day_bot_token is not None}")
print(f"Recipients configured: {config.telegram_day_recipients is not None}")
```

---

## 🎪 Success Metrics

### Signal Quality Indicators
- **R:R Ratio:** All signals ≥ 1.5R (target 2.0R+)
- **Confidence:** All signals ≥ 70% (target 80%+)
- **Confluence:** Minimum 2 factors (target 3-4 factors)
- **Validity:** 6-hour lifespan per signal

### System Performance
- **Generation Time:** < 30 seconds per execution
- **Signal Count:** 2-5 signals per day typically
- **Success Rate:** 60%+ based on confluence scoring
- **Memory Usage:** < 200MB increase per execution

### Integration Health
- **Scheduler:** Executes every hour at minute 0
- **Database:** All signals stored with proper metadata
- **Telegram:** Notifications sent within 30 seconds
- **Dashboard:** Real-time signal display with 6-hour validity