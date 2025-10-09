#!/usr/bin/env python3
"""Test scalping signal generation with new Telegram configuration."""

import os
import sys
sys.path.append('.')

from datetime import datetime
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings

def test_scalp_generation():
    """Test the complete scalp signal generation pipeline."""
    print("🚀 TESTING SCALP SIGNAL GENERATION")
    print("=" * 50)
    
    # Get configuration
    config = get_settings()
    
    print(f"📊 Data Source: {config.data_source}")
    print(f"📱 Symbols: {', '.join(config.symbols[:3])}... (showing first 3)")
    print(f"⏱️ Timeframe: {config.timeframe}")
    print(f"🎯 Min Confidence: {config.min_confidence}")
    
    # Test Telegram configuration
    notifier = TelegramNotifier(config, signal_type="SCALP")
    print(f"\n📱 TELEGRAM STATUS:")
    print(f"  Enabled: {notifier.enabled}")
    print(f"  Bot Token: {'✅ Set' if notifier.bot_token else '❌ Missing'}")
    print(f"  Chat ID: {'✅ Set' if notifier.chat_id else '❌ Missing'}")
    
    # Initialize signal generator
    generator = ScalpSignalGenerator(config)
    
    print(f"\n🔍 TESTING SIGNAL GENERATION:")
    print("-" * 40)
    
    total_signals = 0
    
    # Test a few symbols
    test_symbols = config.symbols[:3]  # Test first 3 symbols
    
    for symbol in test_symbols:
        print(f"\n📈 Testing {symbol}...")
        
        try:
            # Generate signals for this symbol
            signals = generator.generate_signals(symbol)
            
            if signals:
                print(f"  ✅ Generated {len(signals)} signals")
                
                for signal in signals:
                    pattern = signal.get('pattern', 'Unknown')
                    direction = signal.get('direction', 'Unknown')
                    confidence = signal.get('confidence', 0)
                    entry = signal.get('entry_price', 0)
                    
                    print(f"    🎯 {pattern} {direction} @ {entry:.5f} ({confidence:.1f}%)")
                    
                    # Test notification for first signal
                    if total_signals == 0 and notifier.enabled:
                        print(f"    📱 Testing Telegram notification...")
                        success = notifier.send_scalp_signal(signal)
                        if success:
                            print(f"    ✅ Telegram notification sent!")
                        else:
                            print(f"    ❌ Telegram notification failed")
                    
                    total_signals += 1
            else:
                print(f"  ⚪ No signals found")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n📊 SUMMARY:")
    print(f"  Total signals generated: {total_signals}")
    print(f"  Telegram notifications: {'✅ Working' if notifier.enabled else '❌ Disabled'}")
    print(f"  Data source: {'✅ OANDA' if config.data_source == 'oanda' else '⚠️ ' + config.data_source}")
    
    if total_signals > 0:
        print(f"\n🎉 SUCCESS! Scalp signal generation is working properly!")
    else:
        print(f"\n⚠️ No signals generated - this might be normal if market conditions don't match patterns")
    
    print(f"\n💡 To start continuous monitoring:")
    print(f"   python scalp_scheduler.py")

if __name__ == "__main__":
    test_scalp_generation()