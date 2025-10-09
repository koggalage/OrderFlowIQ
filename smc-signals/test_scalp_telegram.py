#!/usr/bin/env python3
"""Test SCALP signal Telegram notification formatting."""

import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings
from smc_signals.storage.database import DatabaseManager


def test_scalp_telegram_formatting():
    """Test SCALP signal Telegram message formatting."""
    print("🧪 Testing SCALP Telegram Notification Formatting")
    print("=" * 60)
    
    try:
        # Initialize components
        config = get_settings()
        generator = ScalpSignalGenerator(config)
        telegram = TelegramNotifier(config)
        db = DatabaseManager()
        
        # Generate SCALP signals
        print("📊 Generating SCALP signals...")
        signals = generator.generate_signals()
        print(f"✅ Generated {len(signals)} SCALP signals")
        
        if not signals:
            print("⚠️  No SCALP signals generated - this is normal depending on market conditions")
            return
        
        # Test different signal types
        scalp_signals = [s for s in signals if s.get('signal_type') == 'scalp']
        print(f"🎯 Found {len(scalp_signals)} SCALP signals")
        
        # Test first few signals
        test_count = min(3, len(scalp_signals))
        for i in range(test_count):
            signal = scalp_signals[i]
            print(f"\n📨 Testing SCALP Signal #{i+1}")
            print("-" * 40)
            
            # Show signal details
            print(f"Symbol: {signal.get('symbol')}")
            print(f"Pattern: {signal.get('pattern')}")
            print(f"Direction: {signal.get('direction')}")
            print(f"Timeframe: {signal.get('timeframe')}")
            print(f"Signal Type: {signal.get('signal_type')}")
            print(f"Confidence: {signal.get('confidence', 'N/A')}%")
            
            # Format message
            message = telegram._format_signal_message(signal)
            print(f"\n📲 Telegram Message:")
            print("─" * 30)
            print(message)
            print("─" * 30)
            
            # Check message properties
            print(f"📏 Message length: {len(message)} characters")
            print(f"🔧 Valid format: {'✅' if len(message) < 4096 else '❌'}")
            
            # Test saving to database (shows database integration works)
            try:
                signal_ids = db.save_signals([signal])
                print(f"💾 Database save: ✅ (ID: {signal_ids[0]})")
            except Exception as e:
                print(f"💾 Database save: ❌ ({str(e)[:50]}...)")
        
        print(f"\n🎉 SCALP Telegram formatting test complete!")
        print(f"📊 Signal types found: {set(s.get('signal_type', 'unknown') for s in signals)}")
        print(f"📈 Patterns found: {set(s.get('pattern', 'unknown') for s in scalp_signals)}")
        print(f"⏱️  Timeframes: {set(s.get('timeframe', 'unknown') for s in scalp_signals)}")
        
    except Exception as e:
        print(f"❌ Error during SCALP Telegram test: {e}")
        import traceback
        traceback.print_exc()


def show_telegram_config_help():
    """Show help for configuring Telegram."""
    print("\n🔧 Telegram Configuration Help")
    print("=" * 60)
    print("To enable Telegram notifications, you need to:")
    print("")
    print("1. Create a Telegram bot:")
    print("   - Message @BotFather on Telegram")
    print("   - Send /newbot and follow instructions")
    print("   - Copy the bot token")
    print("")
    print("2. Get your chat ID:")
    print("   - Message your bot or add it to a channel")
    print("   - Visit: https://api.telegram.org/bot<TOKEN>/getUpdates")
    print("   - Find the chat ID in the response")
    print("")
    print("3. Set environment variables:")
    print("   $env:SMC_TELEGRAM_BOT_TOKEN='your_bot_token_here'")
    print("   $env:SMC_TELEGRAM_RECIPIENTS='your_chat_id_here'")
    print("   $env:SMC_TELEGRAM_ENABLED='true'")
    print("")
    print("4. Or create a .env file in the project root:")
    print("   SMC_TELEGRAM_BOT_TOKEN=your_bot_token_here")
    print("   SMC_TELEGRAM_RECIPIENTS=your_chat_id_here")
    print("   SMC_TELEGRAM_ENABLED=true")


if __name__ == "__main__":
    test_scalp_telegram_formatting()
    show_telegram_config_help()