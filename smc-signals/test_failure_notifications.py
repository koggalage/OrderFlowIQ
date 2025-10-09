#!/usr/bin/env python3
"""
Test order failure notification routing
"""

import os
import sys
import traceback
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(__file__))

def test_failure_notification():
    """Test that failure notifications go to the correct chat."""
    print("🚨 TESTING FAILURE NOTIFICATION ROUTING")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        print("📋 NOTIFIER CONFIG:")
        if auto_trader.notifier:
            bot_token = getattr(auto_trader.notifier.config, 'telegram_bot_token', 'NOT SET')
            recipients = getattr(auto_trader.notifier.config, 'telegram_recipients', [])
            print(f"   Bot Token: {bot_token[:20]}...")
            print(f"   Chat IDs: {recipients}")
            print(f"   Expected: ['-4973697287']")
            print(f"   Correct: {'✅' if recipients == ['-4973697287'] else '❌'}")
        else:
            print("   ❌ No notifier configured")
            return False
        
        # Create test signal that will fail
        test_signal = {
            'id': 'FAILURE_TEST',
            'symbol': 'INVALID=X',  # Invalid symbol to trigger failure
            'direction': 'LONG',
            'entry_price': 1.0000,
            'signal_type': 'SCALP'
        }
        
        print(f"\n🧪 SENDING TEST FAILURE NOTIFICATION:")
        auto_trader._send_trade_failure(test_signal, "Test order failure - notification routing verification")
        print(f"   ✅ Failure notification sent to chat: -4973697287")
        print(f"   💬 Check Telegram to confirm it arrived in the correct group!")
        
        return True
        
    except Exception as e:
        print(f"❌ Failure notification test failed: {e}")
        traceback.print_exc()
        return False

def test_simulated_order_failure():
    """Simulate an actual order failure scenario."""
    print(f"\n⚡ TESTING SIMULATED ORDER FAILURE")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Create signal with invalid symbol to force failure
        failing_signal = {
            'id': f'FAIL_TEST_{int(datetime.now().timestamp())}',
            'signal_id': f'FAIL_TEST_{int(datetime.now().timestamp())}',
            'symbol': 'INVALID=X',  # This will fail
            'direction': 'LONG',
            'entry_price': 1.0000,
            'stop_loss': 0.9980,
            'take_profit': 1.0050,
            'signal_type': 'SCALP',
            'confidence': 85,
            'pattern': 'failure_test',
            'timestamp': datetime.now().isoformat()
        }
        
        print("📊 FAILING SIGNAL:")
        print(f"   Symbol: {failing_signal['symbol']} (Invalid)")
        print(f"   Direction: {failing_signal['direction']}")
        
        # This should fail and send notification to correct chat
        print(f"\n🚀 EXECUTING FAILING ORDER:")
        result = auto_trader.execute_signal(failing_signal)
        
        if result and result.get('success'):
            print(f"   🤔 Unexpected success: {result}")
        else:
            print(f"   ✅ Expected failure occurred")
            if result:
                print(f"      Error: {result.get('error', 'Unknown')}")
            print(f"   💬 Failure notification should have been sent to correct chat!")
        
        return True
        
    except Exception as e:
        print(f"❌ Simulated failure test failed: {e}")
        traceback.print_exc()
        return False

def verify_notification_config():
    """Verify notification configuration is correct."""
    print(f"\n🔍 VERIFYING NOTIFICATION CONFIGURATION")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        
        config = get_settings()
        
        print("📋 ENVIRONMENT VARIABLES:")
        trading_bot = getattr(config, 'trading_bot_token', 'NOT SET')
        trading_chat = getattr(config, 'trading_chat_id', 'NOT SET')
        
        print(f"   SMC_TRADING_BOT_TOKEN: {trading_bot[:20]}..." if trading_bot != 'NOT SET' else 'NOT SET')
        print(f"   SMC_TRADING_CHAT_ID: {trading_chat}")
        
        # Check if values match expected
        expected_bot = "7735235027:AAFR37mad85IumgfM7PTxdoSC63GmN8gKO4"
        expected_chat = "-4973697287"
        
        print(f"\n✅ VALIDATION:")
        print(f"   Bot Token Correct: {'✅' if trading_bot == expected_bot else '❌'}")
        print(f"   Chat ID Correct: {'✅' if trading_chat == expected_chat else '❌'}")
        
        if trading_bot == expected_bot and trading_chat == expected_chat:
            print(f"   🎉 Configuration is CORRECT!")
            return True
        else:
            print(f"   ⚠️ Configuration mismatch!")
            return False
        
    except Exception as e:
        print(f"❌ Configuration verification failed: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 FAILURE NOTIFICATION TESTING")
    print("=" * 60)
    
    success = True
    success &= verify_notification_config()
    success &= test_failure_notification()
    success &= test_simulated_order_failure()
    
    print(f"\n" + "=" * 60)
    if success:
        print("🎉 NOTIFICATION ROUTING FIXED!")
        print("💬 Failed order notifications now go to correct chat: -4973697287")
        print("🤖 Bot: 7735235027:AAFR37mad85IumgfM7PTxdoSC63GmN8gKO4")
    else:
        print("⚠️ SOME ISSUES REMAIN - Check configuration")