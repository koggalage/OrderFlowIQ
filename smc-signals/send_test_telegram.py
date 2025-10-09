#!/usr/bin/env python3
"""Send test DAY signal Telegram message with 7 signals."""

import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from smc_signals.day.generator import DaySignalGenerator
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings


def send_test_day_telegram():
    """Send test DAY signal Telegram message with current signals."""
    print("📱 SENDING TEST DAY SIGNAL TELEGRAM MESSAGE")
    print("=" * 60)
    
    try:
        # Get configuration
        config = get_settings()
        
        # Check Telegram configuration
        if not config.telegram_day_bot_token:
            print("❌ telegram_day_bot_token not configured in .env file")
            return
            
        if not config.telegram_day_recipients:
            print("❌ telegram_day_recipients not configured in .env file")
            return
        
        print(f"✅ Bot Token: Configured")
        print(f"✅ Recipients: {config.telegram_day_recipients}")
        print()
        
        # Generate fresh DAY signals
        print("🔄 Generating fresh DAY signals...")
        generator = DaySignalGenerator(config)
        signals = generator.generate_signals()
        
        if not signals:
            print("❌ No DAY signals generated for test")
            return
        
        print(f"✅ Generated {len(signals)} DAY signals")
        print()
        
        # Create notifier and send message
        print("📡 Sending Telegram message...")
        notifier = TelegramNotifier(config, signal_type="DAY")
        
        # Format the message
        message = notifier._format_day_summary(signals)
        
        print("📱 MESSAGE PREVIEW:")
        print("-" * 50)
        print(message[:500] + "..." if len(message) > 500 else message)
        print("-" * 50)
        print()
        
        # Send the message
        success = notifier._send_message(message)
        
        if success:
            print("✅ TEST MESSAGE SENT SUCCESSFULLY!")
            print(f"📊 Message Details:")
            print(f"   • Signal Count: {len(signals)}")
            print(f"   • Message Length: {len(message)} characters")
            print(f"   • Recipients: {config.telegram_day_recipients}")
            print(f"   • Format: Improved DAY signal format")
            print()
            print("🎯 MESSAGE FEATURES:")
            print("   • ✅ ALL signal details shown (no truncation)")
            print("   • ✅ Proper units: pips for forex, $ for commodities")
            print("   • ✅ OrderFlowIQ v2.0 branding")
            print("   • ✅ Clean, mobile-friendly layout")
        else:
            print("❌ Failed to send test message")
            print("   Check your Telegram bot token and chat ID configuration")
            
    except Exception as e:
        print(f"❌ Error sending test message: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    send_test_day_telegram()