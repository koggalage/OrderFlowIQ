#!/usr/bin/env python3
"""Test Telegram scalping notifications with new bot and chat ID."""

import os
import sys
sys.path.append('.')

from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings

def test_scalp_telegram():
    """Test the Telegram scalp notification with new credentials."""
    print("🚀 TESTING SCALP TELEGRAM NOTIFICATIONS")
    print("=" * 50)
    
    # Force reload configuration
    config = get_settings()
    
    print(f"📱 Bot Token: {config.telegram_scalp_bot_token[:20]}...")
    print(f"💬 Chat ID: {config.telegram_scalp_recipients}")
    print(f"✅ Telegram Enabled: {config.telegram_enabled}")
    
    # Create notifier for SCALP signals
    notifier = TelegramNotifier(config, signal_type="SCALP")
    
    print(f"\n🤖 Notifier Status:")
    print(f"  Enabled: {notifier.enabled}")
    print(f"  Bot Token: {notifier.bot_token[:20] if notifier.bot_token else 'None'}...")
    print(f"  Chat ID: {notifier.chat_id}")
    
    # Create a test scalp signal
    test_signal = {
        'symbol': 'EURUSD=X',
        'direction': 'LONG',
        'pattern': 'fvg_tap',
        'confidence': 85.0,
        'entry_price': 1.08950,
        'sl_price': 1.08700,
        'tp_price': 1.09300,
        'rr_ratio': 1.4,
        'timestamp': '2025-10-08T17:45:00Z'
    }
    
    print(f"\n📨 TEST MESSAGE:")
    print("-" * 30)
    
    if notifier.enabled:
        try:
            # Send test notification
            success = notifier.send_scalp_signal(test_signal)
            
            if success:
                print("✅ SUCCESS! Telegram notification sent!")
                print("🎉 Check your Telegram group for the test message")
            else:
                print("❌ FAILED to send Telegram notification")
                print("🔍 Check bot token and chat ID")
                
        except Exception as e:
            print(f"❌ ERROR sending notification: {e}")
    else:
        print("❌ Telegram notifier is disabled")
        print("💡 Check your configuration")

if __name__ == "__main__":
    test_scalp_telegram()