#!/usr/bin/env python3
"""
Debug SCALP message format - trace what's actually being called
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from smc_signals.config import Settings
from smc_signals.notifications.telegram import TelegramNotifier

print("🔍 Direct SCALP Message Format Test")
print("=" * 50)

# Create test signals
test_signals = [
    {
        'symbol': 'EURUSD=X',
        'direction': 'LONG', 
        'confidence': 85.0,
        'entry_price': 1.1158,
        'stop_loss': 1.1138,
        'take_profit': 1.1198,
        'rr_ratio': 2.0,
        'pattern': 'SCALP',
        'timeframe': '15m',
        'reasoning': 'Quick scalping opportunity'
    },
    {
        'symbol': 'GBPUSD=X',
        'direction': 'SHORT',
        'confidence': 78.0, 
        'entry_price': 1.2750,
        'stop_loss': 1.2770,
        'take_profit': 1.2710,
        'rr_ratio': 2.0,
        'pattern': 'SCALP',
        'timeframe': '15m',
        'reasoning': 'Bearish momentum'
    },
    {
        'symbol': 'USDJPY=X',
        'direction': 'LONG',
        'confidence': 82.0,
        'entry_price': 149.50,
        'stop_loss': 149.30,
        'take_profit': 149.90,
        'rr_ratio': 2.0,
        'pattern': 'SCALP', 
        'timeframe': '15m',
        'reasoning': 'Bullish breakout'
    },
    {
        'symbol': 'AUDUSD=X',
        'direction': 'SHORT',
        'confidence': 75.0,
        'entry_price': 0.6680,
        'stop_loss': 0.6700,
        'take_profit': 0.6640,
        'rr_ratio': 2.0,
        'pattern': 'SCALP',
        'timeframe': '15m', 
        'reasoning': 'Resistance rejection'
    }
]

try:
    # Test the formatting function directly
    config = Settings()
    config.telegram_scalp_bot_token = "8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0"
    config.telegram_scalp_recipients = ["-4863036254"]
    
    notifier = TelegramNotifier(config=config, signal_type="SCALP")
    
    print(f"📝 Testing _format_scalp_summary with {len(test_signals)} signals...")
    
    # Call the formatting function directly
    formatted_message = notifier._format_scalp_summary(test_signals)
    
    print("📄 Formatted Message:")
    print("-" * 50)
    print(formatted_message)
    print("-" * 50)
    
    # Check for problematic text
    if "dashboard" in formatted_message.lower():
        print("❌ FOUND DASHBOARD REFERENCE!")
        print("🔍 This is the source of the problem")
    else:
        print("✅ No dashboard references found")
    
    if "... and" in formatted_message:
        print("❌ FOUND '... and X more' TEXT!")
        print("🔍 This is causing the issue")
    else:
        print("✅ No '... and X more' text found")
        
    print(f"\n📊 Message length: {len(formatted_message)} characters")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()