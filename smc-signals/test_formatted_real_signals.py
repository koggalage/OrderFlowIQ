#!/usr/bin/env python3
"""Test scalp generation and send all signals in one formatted message."""

import os
import sys
sys.path.append('.')

from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings

def test_formatted_scalp_with_real_signals():
    """Generate real signals and send them in one formatted message."""
    print("🚀 TESTING FORMATTED SCALP WITH REAL SIGNALS")
    print("=" * 50)
    
    # Get configuration
    config = get_settings()
    
    # Test with major forex pairs
    test_symbols = ["EURUSD=X", "GBPUSD=X", "USDJPY=X"]
    
    print(f"📊 Data Source: {config.data_source}")
    print(f"📱 Testing Symbols: {', '.join(test_symbols)}")
    
    # Test Telegram configuration
    notifier = TelegramNotifier(config, signal_type="SCALP")
    print(f"\n📱 TELEGRAM STATUS:")
    print(f"  Enabled: {notifier.enabled}")
    print(f"  Bot Token: {'✅ Set' if notifier.bot_token else '❌ Missing'}")
    print(f"  Chat ID: {'✅ Set' if notifier.chat_id else '❌ Missing'}")
    
    print(f"\n🔍 GENERATING SIGNALS:")
    print("-" * 40)
    
    # Initialize generator
    generator = ScalpSignalGenerator(config)
    
    # Collect all signals
    all_signals = []
    
    for symbol in test_symbols:
        print(f"\n📈 Processing {symbol}...")
        
        try:
            # Generate signals for this symbol (pass as list)
            signals = generator.generate_signals([symbol])
            
            if signals:
                print(f"  ✅ Generated {len(signals)} signals")
                
                for signal in signals:
                    pattern = signal.get('pattern', 'Unknown')
                    direction = signal.get('direction', 'Unknown')
                    confidence = signal.get('confidence', 0)
                    entry = signal.get('entry_price', 0)
                    
                    print(f"    🎯 {pattern} {direction} @ {entry:.5f} ({confidence:.1f}%)")
                    all_signals.append(signal)
            else:
                print(f"  ⚪ No signals found")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n📊 SIGNAL SUMMARY:")
    print("-" * 40)
    print(f"  Total Signals: {len(all_signals)}")
    
    if all_signals:
        print(f"  Signal Details:")
        for i, signal in enumerate(all_signals, 1):
            symbol = signal.get('symbol', 'Unknown').replace('=X', '')
            pattern = signal.get('pattern', 'Unknown')
            direction = signal.get('direction', 'Unknown')
            confidence = signal.get('confidence', 0)
            print(f"    {i}. {symbol} {direction} - {pattern} ({confidence:.1f}%)")
    
    # Test the formatted message
    if all_signals:
        print(f"\n📱 TESTING FORMATTED MESSAGE:")
        print("=" * 50)
        
        try:
            # Show formatted message
            formatted_message = notifier._format_scalp_signals_professional(all_signals)
            print("📝 FORMATTED MESSAGE PREVIEW:")
            print("-" * 30)
            print(formatted_message)
            print("-" * 30)
            
            # Send formatted message if enabled
            if notifier.enabled:
                print(f"\n📱 SENDING FORMATTED MESSAGE...")
                success = notifier.send_scalp_signals_formatted(all_signals)
                if success:
                    print(f"✅ SUCCESS! Formatted message sent with {len(all_signals)} signals!")
                else:
                    print(f"❌ Failed to send formatted message")
            else:
                print(f"\n📱 Telegram disabled - formatted message ready but not sent")
                
        except Exception as e:
            print(f"❌ Error with formatted message: {e}")
    else:
        print(f"\n⚪ No signals to send - this is normal if current market conditions don't match SMC patterns")
    
    print(f"\n🎉 FORMATTING TEST COMPLETE!")
    print(f"📱 Your scalp scheduler will now send messages exactly like this")
    print(f"🚀 Start with: python scalp_scheduler.py")

if __name__ == "__main__":
    test_formatted_scalp_with_real_signals()