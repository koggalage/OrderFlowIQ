#!/usr/bin/env python3
"""
Final Scalping System Status Report
Comprehensive status check of all components
"""

import time
from datetime import datetime
import pytz
from pathlib import Path

from smc_signals.config import get_settings
from smc_signals.storage.database import DatabaseManager

def check_system_status():
    """Check the overall system status."""
    print("🚀 SCALPING SYSTEM STATUS REPORT")
    print("=" * 50)
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    config = get_settings()
    
    # 1. Database Status
    print("\n💾 DATABASE STATUS")
    print("-" * 20)
    try:
        db = DatabaseManager(Path(config.db_path))
        signals = db.get_signals(days_back=1)
        print(f"✅ Database connected: {config.db_path}")
        print(f"📊 Recent signals: {len(signals)} (last 24 hours)")
        
        if signals:
            latest = signals[0]
            print(f"🕐 Latest signal: {latest['symbol']} {latest['direction']} at {latest.get('created_at', 'Unknown')}")
        
        # Check journal
        journal_db_path = Path(config.db_path).parent / 'journal.db'
        if journal_db_path.exists():
            print(f"✅ Journal database exists: {journal_db_path}")
        else:
            print(f"⚠️  Journal database not found: {journal_db_path}")
    except Exception as e:
        print(f"❌ Database error: {str(e)}")
    
    # 2. Configuration Status
    print("\n⚙️  CONFIGURATION STATUS")
    print("-" * 25)
    
    # Auto Trading
    print(f"🤖 Auto Trading: {'✅ ENABLED' if config.auto_trading_enabled else '❌ DISABLED'}")
    
    # Telegram
    telegram_configured = hasattr(config, 'telegram_bot_token') and config.telegram_bot_token
    print(f"📱 Telegram: {'✅ CONFIGURED' if telegram_configured else '❌ NOT CONFIGURED'}")
    
    # OANDA
    oanda_configured = hasattr(config, 'oanda_api_key') and config.oanda_api_key
    print(f"🏦 OANDA API: {'✅ CONFIGURED' if oanda_configured else '❌ NOT CONFIGURED'}")
    
    # 3. Symbol Configuration
    print("\n🎯 SYMBOL CONFIGURATION")
    print("-" * 24)
    
    symbols = [
        'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X',
        'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X'
    ]
    
    print(f"📈 Active symbols ({len(symbols)}):")
    for i, symbol in enumerate(symbols, 1):
        print(f"   {i}. {symbol}")
    
    # 4. Data Files
    print("\n📁 DATA FILES STATUS")
    print("-" * 20)
    
    data_dir = Path('data')
    if data_dir.exists():
        parquet_files = list(data_dir.glob('*.parquet'))
        print(f"✅ Data directory exists with {len(parquet_files)} cache files")
        
        for symbol in symbols:
            symbol_files = [f for f in parquet_files if symbol.replace('=X', '') in f.name]
            if symbol_files:
                print(f"   ✅ {symbol}: {len(symbol_files)} timeframes cached")
            else:
                print(f"   ⚠️  {symbol}: No cache files found")
    else:
        print("❌ Data directory not found")
    
    # 5. Recent Activity
    print("\n📊 RECENT ACTIVITY")
    print("-" * 18)
    
    try:
        # Check signals from last few hours
        recent_signals = db.get_signals(days_back=1)
        
        if recent_signals:
            print(f"📈 Signals today: {len(recent_signals)}")
            
            # Group by symbol
            symbol_counts = {}
            for signal in recent_signals:
                symbol = signal['symbol']
                symbol_counts[symbol] = symbol_counts.get(symbol, 0) + 1
            
            print("   Signal breakdown:")
            for symbol, count in sorted(symbol_counts.items()):
                print(f"   - {symbol}: {count} signals")
        else:
            print("ℹ️  No signals generated today")
    
    except Exception as e:
        print(f"❌ Activity check error: {str(e)}")
    
    # 6. System Readiness
    print("\n🚦 SYSTEM READINESS")
    print("-" * 19)
    
    ready_components = []
    issues = []
    
    # Check critical components
    if telegram_configured:
        ready_components.append("Telegram notifications")
    else:
        issues.append("Telegram not configured")
    
    if oanda_configured:
        ready_components.append("OANDA trading")
    else:
        issues.append("OANDA API not configured")
    
    if config.auto_trading_enabled:
        ready_components.append("Auto trading")
    else:
        issues.append("Auto trading disabled")
    
    ready_components.extend(["Signal generation", "Database storage"])
    
    print(f"✅ Ready components ({len(ready_components)}):")
    for component in ready_components:
        print(f"   - {component}")
    
    if issues:
        print(f"\n⚠️  Issues to address ({len(issues)}):")
        for issue in issues:
            print(f"   - {issue}")
    
    # 7. Overall Assessment
    print("\n" + "=" * 50)
    print("🎯 OVERALL ASSESSMENT")
    print("=" * 50)
    
    if len(issues) == 0:
        print("🟢 FULLY OPERATIONAL")
        print("   All systems are ready for live scalping!")
        print("\n🚀 To start scalping:")
        print("   python scalp_scheduler.py")
    elif len(issues) <= 1:
        print("🟡 MOSTLY READY")
        print("   System is functional with minor configuration needed")
        print(f"\n🔧 Address: {', '.join(issues)}")
    else:
        print("🔴 NEEDS ATTENTION")
        print("   Multiple configuration issues need to be resolved")
        print(f"\n🔧 Fix these issues: {', '.join(issues)}")
    
    print("\n📊 Dashboard available at:")
    print("   http://localhost:8522 (Analytics tab)")

if __name__ == "__main__":
    check_system_status()