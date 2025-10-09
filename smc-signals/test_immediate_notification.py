#!/usr/bin/env python3
"""
Test immediate Telegram notifications for scalp signals.
"""
import os
from dotenv import load_dotenv
load_dotenv()

from smc_signals.config import get_settings
from smc_signals.notifications.telegram import TelegramNotifier

def test_immediate_notification():
    """Test sending an immediate scalp signal notification."""
    
    # Create sample FVG tap signal
    sample_signal = {
        'symbol': 'EURUSD=X',
        'direction': 'LONG',
        'entry_price': 1.0850,
        'stop_loss': 1.0835,
        'take_profit': 1.0880,
        'confidence': 0.75,
        'pattern': 'FVG_TAP_BULLISH',
        'timeframe': '15m',
        'risk_reward': 2.0,
        'rr_ratio': 2.0
    }
    
    print("🧪 Testing Immediate SCALP Telegram Notification")
    print("=" * 50)
    
    # Initialize notifier
    config = get_settings()
    notifier = TelegramNotifier(config, signal_type="SCALP")
    
    print(f"Bot Token: {notifier.bot_token[:10]}..." if notifier.bot_token else "❌ No bot token")
    print(f"Chat ID: {notifier.chat_id}")
    print(f"Enabled: {notifier.enabled}")
    
    if not notifier.enabled:
        print("\n❌ Telegram not enabled. Please run setup_scalp_telegram.py first!")
        return
    
    print(f"\n📤 Sending test FVG tap signal...")
    success = notifier.send_scalp_signal(sample_signal)
    
    if success:
        print("✅ Immediate notification sent successfully!")
        print("💡 You should receive an instant alert on Telegram!")
    else:
        print("❌ Failed to send notification")
        print("💡 Check your bot token and chat ID in .env file")

if __name__ == "__main__":
    test_immediate_notification()