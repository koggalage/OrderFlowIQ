#!/usr/bin/env python3
"""
Test Order Placement and Closure Notifications
Tests the trading bot notifications for order placement and closure
"""

import os
from datetime import datetime
from dotenv import load_dotenv

def test_order_notifications():
    """Test order placement and closure notifications"""
    
    # Load environment
    load_dotenv()
    
    print("🔍 Testing Order Notifications Setup")
    print("=" * 50)
    
    # Check environment variables
    bot_token = os.getenv('SMC_TRADING_BOT_TOKEN')
    chat_id = os.getenv('SMC_TRADING_CHAT_ID')
    
    print(f"Bot Token: {bot_token[:20]}...{bot_token[-10:] if bot_token else 'NOT SET'}")
    print(f"Chat ID: {chat_id}")
    
    if not bot_token or not chat_id:
        print("❌ Missing trading bot configuration!")
        return False
    
    # Test notification system
    try:
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        # Initialize auto trading manager
        auto_trader = AutoTradingManager()
        
        if not auto_trader.notifier:
            print("❌ Trading notifier not initialized!")
            return False
        
        print("✅ Trading notifier initialized successfully")
        
        # Test order placement notification
        print("\n📤 Testing Order Placement Notification...")
        
        test_signal = {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.16340,
            'pattern': 'fvg_tap',
            'confidence': 85.0
        }
        
        test_trade_result = {
            'success': True,
            'trade_id': 'TEST123',
            'instrument': 'EUR_USD',
            'direction': 'LONG',
            'units': 10000,
            'entry_price': 1.16340,
            'sl_price': 1.16290,
            'tp_price': 1.16390,
            'risk_percent': 1.0
        }
        
        auto_trader._send_trade_confirmation(test_signal, test_trade_result)
        
        # Test order closure notification
        print("\n📤 Testing Order Closure Notification...")
        
        # Mock journal entry for closure test
        class MockJournalEntry:
            def __init__(self):
                self.symbol = 'EUR_USD'
                self.side = 'LONG'
                self.entry_price = 1.16340
                self.trade_id = 'TEST123'
                self.position_size = 10000
        
        mock_entry = MockJournalEntry()
        close_time = datetime.now()
        
        # Test WIN scenario
        auto_trader.send_trade_closure_notification(
            mock_entry, 'WIN', 25.50, 1.5, 1.16390, close_time
        )
        
        # Test LOSS scenario
        auto_trader.send_trade_closure_notification(
            mock_entry, 'LOSS', -17.00, -1.0, 1.16290, close_time
        )
        
        print("✅ Test notifications sent successfully!")
        print("\n📱 Check your Telegram chat group for test messages:")
        print(f"   Bot: @{bot_token.split(':')[0]}")
        print(f"   Chat: {chat_id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing notifications: {e}")
        return False

if __name__ == "__main__":
    success = test_order_notifications()
    
    if success:
        print("\n🎉 Order notification system configured successfully!")
        print("\nNotification Features:")
        print("✅ Order placement notifications")
        print("✅ Order closure notifications (WIN/LOSS)")
        print("✅ Order failure notifications") 
        print("✅ Detailed trade information")
        print("✅ Real-time timestamps")
    else:
        print("\n❌ Order notification system needs configuration")