#!/usr/bin/env python3
"""Check the actual TelegramNotifier configuration."""

import os
import sys
sys.path.append('.')

from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings

def check_notifier_config():
    """Check the actual TelegramNotifier instance."""
    print("🔍 CHECKING TELEGRAM NOTIFIER INSTANCE")
    print("=" * 50)
    
    config = get_settings()
    notifier = TelegramNotifier(config, 'SCALP')
    
    print(f"🤖 Notifier enabled: {notifier.enabled}")
    print(f"🔑 Bot token exists: {bool(notifier.bot_token)}")
    print(f"💬 Chat ID exists: {bool(notifier.chat_id)}")
    print(f"🌐 API URL: {notifier.api_url[:50] if notifier.api_url else 'None'}")
    print(f"📱 Signal type: {notifier.signal_type}")
    
    # Check all config fields
    print(f"\n📋 CONFIG DETAILS:")
    print(f"telegram_enabled: {config.telegram_enabled}")
    print(f"telegram_bot_token: {'***' + config.telegram_bot_token[-10:] if config.telegram_bot_token else 'Empty'}")
    print(f"telegram_recipients: {config.telegram_recipients}")
    print(f"telegram_scalp_bot_token: {'***' + config.telegram_scalp_bot_token[-10:] if config.telegram_scalp_bot_token else 'Empty'}")
    print(f"telegram_scalp_recipients: {config.telegram_scalp_recipients}")
    
    # Test if we can send a message (dry run)
    print(f"\n🧪 TEST NOTIFICATION:")
    test_signal = {
        'symbol': 'EURUSD=X',
        'direction': 'LONG',
        'pattern': 'fvg_tap',
        'confidence': 85.0,
        'entry_price': 1.1234,
        'timestamp': '2025-10-08T17:30:00Z'
    }
    
    if notifier.enabled:
        print("✅ Telegram is enabled - would send notification")
        try:
            # This will show what the message format looks like
            message = notifier._format_immediate_scalp_alert(test_signal)
            print(f"📨 Message format:\n{message[:200]}...")
        except Exception as e:
            print(f"❌ Error formatting message: {e}")
    else:
        print("❌ Telegram is disabled - no notifications sent")

if __name__ == "__main__":
    check_notifier_config()