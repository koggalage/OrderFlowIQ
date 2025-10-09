#!/usr/bin/env python3
"""
Test script to verify Telegram notifications are working with the correct chat ID.
"""

import sys
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import Settings

def test_telegram_with_chat_id(chat_id=None):
    """Test Telegram notifications with a specific chat ID."""
    try:
        print("🧪 TELEGRAM NOTIFICATION TEST")
        print("=" * 35)
        
        # Create notifier
        notifier = TelegramNotifier()
        
        # Override chat ID if provided
        if chat_id:
            notifier.chat_id = str(chat_id)
            print(f"Using custom chat ID: {chat_id}")
        else:
            print(f"Using configured chat ID: {notifier.chat_id}")
        
        print(f"Bot token: {notifier.bot_token[:10]}...")
        print()
        
        # Test basic notification
        print("📤 Sending test notification...")
        test_result = notifier.send_test_notification()
        
        if test_result:
            print("✅ Test notification sent successfully!")
        else:
            print("❌ Test notification failed!")
            return False
        
        # Test signal summary
        print("\n📊 Sending test signal summary...")
        
        # Create sample signals
        test_signals = [
            {
                'symbol': 'EURUSD=X',
                'direction': 'LONG',
                'timeframe': '5m',
                'confidence': 85.5,
                'pattern': 'SCALP',
                'rr_ratio': 2.1,
                'entry_price': 1.1045,
                'stop_loss': 1.1035,
                'take_profit': 1.1065
            },
            {
                'symbol': 'GBPUSD=X', 
                'direction': 'SHORT',
                'timeframe': '1m',
                'confidence': 78.2,
                'pattern': 'SCALP',
                'rr_ratio': 1.8,
                'entry_price': 1.2680,
                'stop_loss': 1.2690,
                'take_profit': 1.2662
            }
        ]
        
        summary_result = notifier.send_scalp_summary(test_signals)
        
        if summary_result:
            print("✅ Signal summary sent successfully!")
            print("\n🎉 All Telegram notifications working!")
            return True
        else:
            print("❌ Signal summary failed!")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    # Check if chat ID provided as argument
    chat_id = None
    if len(sys.argv) > 1:
        try:
            chat_id = int(sys.argv[1])
        except ValueError:
            print("❌ Invalid chat ID. Please provide a number.")
            sys.exit(1)
    
    # Run test
    success = test_telegram_with_chat_id(chat_id)
    sys.exit(0 if success else 1)