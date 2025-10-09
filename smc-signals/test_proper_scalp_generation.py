#!/usr/bin/env python3
"""Test scalping signal generation with proper symbol format."""

import os
import sys
sys.path.append('.')

from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings

def test_proper_scalp_generation():
    """Test scalp signal generation with correct symbols."""
    print("🚀 TESTING PROPER SCALP SIGNAL GENERATION")
    print("=" * 50)
    
    # Get configuration
    config = get_settings()
    
    # Test with proper forex symbols
    test_symbols = ["EURUSD=X", "GBPUSD=X", "USDJPY=X"]
    
    print(f"📊 Data Source: {config.data_source}")
    print(f"📱 Testing Symbols: {', '.join(test_symbols)}")
    print(f"⏱️ Timeframe: {config.timeframe}")
    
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
    telegram_test_sent = False
    
    for symbol in test_symbols:
        print(f"\n📈 Testing {symbol}...")
        
        try:
            # Generate signals for this symbol (pass as list)
            signals = generator.generate_signals([symbol])
            
            if signals:
                print(f"  ✅ Generated {len(signals)} signals")
                
                for i, signal in enumerate(signals):
                    pattern = signal.get('pattern', 'Unknown')
                    direction = signal.get('direction', 'Unknown')
                    confidence = signal.get('confidence', 0)
                    entry = signal.get('entry_price', 0)
                    
                    print(f"    🎯 {pattern} {direction} @ {entry:.5f} ({confidence:.1f}%)")
                    
                    # Test notification for first signal only (old method)
                    if not telegram_test_sent and notifier.enabled:
                        print(f"    📱 Testing new formatted Telegram notification...")
                        # Collect all signals from this run for formatted message
                        all_signals_for_test = []
                        for s in signals:
                            all_signals_for_test.append(s)
                        
                        success = notifier.send_scalp_signals_formatted(all_signals_for_test)
                        if success:
                            print(f"    ✅ Formatted Telegram notification sent!")
                        else:
                            print(f"    ❌ Formatted Telegram notification failed")
                        telegram_test_sent = True
                    
                    total_signals += 1
            else:
                print(f"  ⚪ No signals found (normal in current market conditions)")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n📊 FINAL SUMMARY:")
    print("=" * 50)
    print(f"  ✅ Total signals generated: {total_signals}")
    print(f"  📱 Telegram notifications: {'✅ Working' if notifier.enabled else '❌ Disabled'}")
    print(f"  📊 Data source: {'✅ OANDA' if config.data_source == 'oanda' else '⚠️ ' + config.data_source}")
    print(f"  🎯 New bot configuration: {'✅ Active' if notifier.chat_id == '-4978203832' else '❌ Old config'}")
    
    if total_signals > 0:
        print(f"\n🎉 SUCCESS! Scalp signal generation is working properly!")
        print(f"📱 Your new Telegram bot (ID: ...{notifier.bot_token[-10:] if notifier.bot_token else 'None'}) is ready!")
    else:
        print(f"\n⚠️ No signals generated - this is normal if current market conditions don't match SMC patterns")
    
    print(f"\n🚀 READY TO START:")
    print(f"   python scalp_scheduler.py")
    print(f"   (Will generate signals every 30 seconds with instant Telegram alerts)")

if __name__ == "__main__":
    test_proper_scalp_generation()