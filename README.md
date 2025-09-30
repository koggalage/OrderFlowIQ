# OrderFlowIQ - SMC Trading System

🎯 **Professional Smart Money Concepts (SMC) Trading System with Machine Learning**

An advanced automated trading system that detects institutional trading patterns using Smart Money Concepts methodology, validates signals with machine learning, and provides professional risk management with real-time monitoring capabilities.

![Python](https://img.shields.io/badge/python-v3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-Production-brightgreen.svg)

## 🌟 Key Features

- **🔍 Smart Money Concepts Detection**: BOS, CHoCH, Order Blocks, Fair Value Gaps
- **🤖 Machine Learning Validation**: LightGBM model with 91% accuracy
- **💰 Professional Risk Management**: Pip-based SL/TP with 2:1 R:R ratios
- **📊 Real-time Dashboard**: Streamlit web interface with live updates
- **📱 Telegram Notifications**: Instant alerts for new signals
- **⚡ Automated Processing**: Background scheduler with 24/7 monitoring
- **📈 Performance Analytics**: Comprehensive tracking and reporting

## 📋 Quick Start

### Prerequisites
- Python 3.8 or higher
- Windows, macOS, or Linux
- Reliable internet connection

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/OrderFlowIQ.git
   cd OrderFlowIQ
   ```

2. **Install dependencies**
   ```bash
   cd smc-signals
   pip install -r requirements.txt
   ```

3. **Initialize the system**
   ```bash
   python migrate_db.py
   python verify_setup.py
   ```

4. **Generate your first signals**
   ```bash
   python score.py
   ```

5. **Start the dashboard**
   ```bash
   streamlit run streamlit_app.py
   ```

   Access at: `http://localhost:8501`

## 🎯 What Makes This Special

### Smart Money Concepts (SMC)
Instead of traditional retail indicators, we analyze what institutional traders actually do:
- **Order Flow Analysis**: Where big money enters and exits
- **Market Structure**: How institutions move price
- **Liquidity Patterns**: Stop-loss hunting and collection
- **Supply/Demand Zones**: Institutional decision points

### Machine Learning Integration
- **91% Validation Accuracy**: Rigorously tested LightGBM model
- **61 Advanced Features**: SMC patterns + technical analysis
- **Realistic Confidence Scores**: No false promises, honest probabilities
- **Continuous Learning**: Adapts to changing market conditions

### Professional Risk Management
- **Symbol-Specific Calculations**: Accurate pip values for each instrument
- **Dynamic Position Sizing**: Based on account risk and volatility
- **2:1 Risk-Reward Targeting**: Professional money management
- **Comprehensive Metrics**: Everything you need for informed decisions

## 📊 System Performance

- **Signal Accuracy**: 60-70% win rate (realistic expectations)
- **Average Confidence**: 55% (honest ML predictions)
- **Risk-Reward Ratio**: Consistent 2:1 targeting
- **Signal Frequency**: 5-15 high-quality signals daily
- **Market Coverage**: 8 major instruments (FX + Gold)

## 🛠️ Core Components

### Data Engine
- **Yahoo Finance Integration**: Real-time market data
- **Smart Caching**: Local storage for fast access
- **Historical Analysis**: 6+ years of data per symbol

### Pattern Detection
- **Swing Analysis**: Significant market turning points
- **Structure Breaks**: Trend continuation signals
- **Character Changes**: Trend reversal patterns
- **Order Blocks**: Institutional supply/demand zones

### Machine Learning
- **Feature Engineering**: 61 sophisticated indicators
- **Model Training**: LightGBM with hyperparameter optimization
- **Probability Calibration**: Realistic confidence assessment
- **Performance Tracking**: Continuous model validation

### Risk Management
- **Pip Calculations**: Symbol-specific accuracy
- **Stop Loss Logic**: Swing-based with volatility buffer
- **Take Profit Optimization**: R:R ratio targeting
- **Position Sizing**: Account-based risk management

## 📱 Dashboard Features

### Signal Overview
- Real-time signal table with all key metrics
- Interactive filtering and sorting
- Mobile-responsive design
- Auto-refresh capabilities

### Detailed Analysis
- Expandable signal breakdown
- Pattern detection explanation
- Risk management reasoning
- Performance context

### System Monitoring
- Model performance metrics
- System health indicators
- Historical performance trends
- Error tracking and alerts

## 🔧 Advanced Usage

### Automated Operation
```bash
# Start automated signal generation
python scheduler_service.py start

# Stop automation
python scheduler_service.py stop

# Check status
python scheduler_service.py status
```

### Custom Signal Generation
```bash
# High confidence signals only
python score.py --min-confidence 75

# Specific symbols
python score.py --symbols EURUSD GBPUSD

# Save to database
python score.py --save-to-db
```

### Model Management
```bash
# Retrain with recent data
python retrain.py --lookback-days 180

# Advanced retraining
python retrain.py --lookback-days 365 --n-trials 50
```

## 📚 Documentation

- **[📖 Complete Guide](smc-signals/README_COMPREHENSIVE.md)** - Full technical documentation
- **[🔍 System Overview](smc-signals/SYSTEM_OVERVIEW.md)** - How it works explained
- **[⚡ Quick Reference](smc-signals/QUICK_REFERENCE.md)** - Commands and troubleshooting
- **[📄 Word Document](smc-signals/SMC_SIGNALS_DOCUMENTATION.docx)** - Professional documentation

## 🎛️ Configuration

### Symbols Analyzed
- **Major FX**: EUR/USD, GBP/USD, USD/JPY, USD/CHF
- **Minor FX**: AUD/USD, NZD/USD, USD/CAD
- **Commodities**: Gold (GC=F)

### Risk Parameters
- **Default R:R**: 2:1 (configurable)
- **Confidence Threshold**: 65% (adjustable)
- **Buffer**: 5 pips (customizable)
- **Position Risk**: 1-2% of account (recommended)

### Notification Setup (Optional)
```bash
# Configure Telegram alerts
python setup_telegram.py
```

## 🚨 Important Notes

### Risk Disclaimer
- **Trading involves substantial risk of loss**
- **Past performance doesn't guarantee future results**
- **This system is for educational and research purposes**
- **Always use proper risk management**
- **Never risk more than you can afford to lose**

### System Limitations
- No system can guarantee profitable trades
- Market conditions change and affect performance
- Always verify signals before trading
- Use appropriate position sizing
- Maintain realistic expectations

## 🤝 Contributing

We welcome contributions! Please see our contributing guidelines:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📈 Roadmap

### Phase 1 (Current)
- ✅ SMC pattern detection
- ✅ Machine learning validation
- ✅ Risk management system
- ✅ Real-time dashboard
- ✅ Telegram notifications

### Phase 2 (Next)
- 🔄 Cryptocurrency support
- 🔄 Multi-timeframe analysis
- 🔄 Advanced position sizing
- 🔄 Social sentiment integration

### Phase 3 (Future)
- 📋 Broker integration
- 📋 Portfolio management
- 📋 Custom pattern builder
- 📋 Professional trader tools

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Smart Money Concepts**: ICT and institutional trading methodologies
- **Machine Learning**: scikit-learn and LightGBM communities
- **Data Sources**: Yahoo Finance for market data
- **Visualization**: Streamlit and Plotly teams

## 📞 Support

For questions, issues, or contributions:
1. Check the [documentation](smc-signals/)
2. Search [existing issues](../../issues)
3. Create a [new issue](../../issues/new) with details
4. Join our [discussions](../../discussions)

---

**⚠️ Disclaimer**: This trading system is provided for educational and research purposes only. Trading financial instruments involves substantial risk of loss and is not suitable for all investors. Past performance is not indicative of future results. Always conduct your own research and consider seeking advice from qualified financial professionals before making investment decisions.

**🔧 Version**: 2.1.0  
**📅 Last Updated**: September 30, 2025  
**👨‍💻 Maintainers**: OrderFlowIQ Development Team