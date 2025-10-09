#!/usr/bin/env python3
"""
Test trading configuration and order placement
"""

import os
import sys
import traceback
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(__file__))

def test_trading_config():
    """Test trading configuration loading."""
    print("🔧 TESTING TRADING CONFIGURATION")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        # Load config
        config = get_settings()
        
        print("📋 CONFIG VALUES:")
        print(f"   Trading Bot Token: {getattr(config, 'trading_bot_token', 'NOT SET')[:20]}...")
        print(f"   Trading Chat ID: {getattr(config, 'trading_chat_id', 'NOT SET')}")
        print(f"   OANDA Account: {getattr(config, 'oanda_account_id', 'NOT SET')}")
        print(f"   Auto Trading: {getattr(config, 'auto_trading_enabled', 'NOT SET')}")
        
        # Test auto trading manager
        print(f"\n🤖 TESTING AUTO TRADING MANAGER:")
        auto_trader = AutoTradingManager(config)
        print(f"   Enabled: {auto_trader.enabled}")
        print(f"   Trading Client: {'✅' if auto_trader.trading_client else '❌'}")
        print(f"   Notifier: {'✅' if auto_trader.notifier else '❌'}")
        
        # Test notification setup
        if auto_trader.notifier:
            try:
                # Check notifier config
                notifier = auto_trader.notifier
                bot_token = getattr(notifier.config, 'telegram_bot_token', 'NOT SET')
                recipients = getattr(notifier.config, 'telegram_recipients', [])
                
                print(f"   Bot Token: {bot_token[:20]}..." if bot_token != 'NOT SET' else 'NOT SET')
                print(f"   Recipients: {recipients}")
                
            except Exception as e:
                print(f"   ❌ Notifier config error: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        traceback.print_exc()
        return False

def test_sample_order():
    """Test sample order placement (dry run)."""
    print(f"\n🚀 TESTING SAMPLE ORDER PLACEMENT")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Create test signal
        test_signal = {
            'id': 'TEST_001',
            'signal_id': 'TEST_001',
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.1000,
            'stop_loss': 1.0980,
            'take_profit': 1.1050,
            'signal_type': 'SCALP',
            'confidence': 85,
            'pattern': 'test_pattern',
            'timestamp': datetime.now().isoformat()
        }
        
        print("📊 TEST SIGNAL:")
        print(f"   Symbol: {test_signal['symbol']}")
        print(f"   Direction: {test_signal['direction']}")
        print(f"   Entry: {test_signal['entry_price']}")
        
        # Test signal validation
        should_execute = auto_trader.should_execute_signal(test_signal)
        print(f"   Should Execute: {'✅' if should_execute else '❌'}")
        
        if should_execute:
            print(f"\n💡 Ready for live trading!")
            # Uncomment to test actual order placement (BE CAREFUL!)
            # result = auto_trader.execute_signal(test_signal)
            # print(f"   Execution Result: {result}")
        else:
            print(f"\n⚠️ Signal validation failed - check configuration")
        
        return True
        
    except Exception as e:
        print(f"❌ Order test failed: {e}")
        traceback.print_exc()
        return False

def test_notification():
    """Test failure notification routing."""
    print(f"\n📢 TESTING NOTIFICATION ROUTING")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Test notification
        test_signal = {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'id': 'TEST_NOTIFICATION'
        }
        
        if auto_trader.notifier:
            print("✅ Sending test failure notification...")
            auto_trader._send_trade_failure(test_signal, "Test failure message")
            print("✅ Test notification sent!")
        else:
            print("❌ No notifier configured")
        
        return True
        
    except Exception as e:
        print(f"❌ Notification test failed: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 TRADING SYSTEM DIAGNOSTICS")
    print("=" * 60)
    
    success = True
    success &= test_trading_config()
    success &= test_sample_order()
    success &= test_notification()
    
    print(f"\n" + "=" * 60)
    if success:
        print("🎉 ALL TESTS PASSED!")
    else:
        print("⚠️ SOME TESTS FAILED - Check configuration")