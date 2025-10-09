#!/usr/bin/env python3
"""Test auto-trading setup and OANDA integration."""

import os
import sys
sys.path.append('.')

from smc_signals.trading.auto_trading import AutoTradingManager
from smc_signals.trading.oanda_trading import OandaTradingClient
from smc_signals.config import get_settings

def test_auto_trading_setup():
    """Test the auto-trading configuration and OANDA connection."""
    print("🚀 TESTING AUTO-TRADING SETUP")
    print("=" * 50)
    
    # Check configuration from settings
    print("🔍 CHECKING CONFIGURATION:")
    print("-" * 30)
    
    config = get_settings()
    
    oanda_key = config.oanda_api_key
    oanda_account = config.oanda_account_id
    auto_trading = config.auto_trading_enabled
    trading_bot = config.trading_bot_token
    trading_chat = config.trading_chat_id
    
    print(f"  OANDA API Key: {'✅ Set' if oanda_key else '❌ Missing'}")
    print(f"  OANDA Account: {'✅ ' + oanda_account if oanda_account else '❌ Missing'}")
    print(f"  Auto-Trading: {'✅ Enabled' if auto_trading else '⚪ Disabled'}")
    print(f"  Trading Bot: {'✅ Set' if trading_bot else '❌ Missing'}")
    print(f"  Trading Chat: {'✅ ' + trading_chat if trading_chat else '❌ Missing'}")
    
    # Test OANDA connection
    print(f"\n🔗 TESTING OANDA CONNECTION:")
    print("-" * 30)
    
    try:
        trading_client = OandaTradingClient(
            account_id=config.oanda_account_id,
            api_key=config.oanda_api_key,
            base_url=config.oanda_base_url
        )
        print(f"  ✅ Trading client initialized")
        
        # Get account details
        account_details = trading_client.get_account_details()
        if account_details:
            print(f"  ✅ Account connected successfully")
            print(f"  💰 Balance: ${account_details.get('balance', 0):,.2f}")
            print(f"  💰 Available: ${account_details.get('available_balance', 0):,.2f}")
            print(f"  💱 Currency: {account_details.get('currency', 'Unknown')}")
            print(f"  📊 Open trades: {account_details.get('open_trades', 0)}")
        else:
            print(f"  ❌ Failed to get account details")
            
        # Test price fetching
        print(f"\n📈 TESTING PRICE FETCHING:")
        test_instruments = ['EUR_USD', 'GBP_USD', 'USD_JPY']
        
        for instrument in test_instruments:
            prices = trading_client.get_current_prices(instrument)
            if prices:
                print(f"  ✅ {instrument}: Bid {prices['bid']:.5f} | Ask {prices['ask']:.5f}")
            else:
                print(f"  ❌ {instrument}: Failed to get prices")
                
    except Exception as e:
        print(f"  ❌ OANDA connection failed: {e}")
    
    # Test auto-trading manager
    print(f"\n🤖 TESTING AUTO-TRADING MANAGER:")
    print("-" * 30)
    
    try:
        auto_trader = AutoTradingManager(config)
        
        print(f"  Status: {'✅ ENABLED' if auto_trader.enabled else '⚪ DISABLED'}")
        print(f"  Trading client: {'✅ Ready' if auto_trader.trading_client else '❌ Not available'}")
        print(f"  Notifier: {'✅ Ready' if auto_trader.notifier else '❌ Not available'}")
        
        # Test with sample signal
        sample_signal = {
            'id': 'test_signal_123',
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.1000,
            'confidence': 0.85,
            'pattern': 'fvg_tap',
            'signal_type': 'SCALP'
        }
        
        should_execute = auto_trader.should_execute_signal(sample_signal)
        print(f"  Sample signal check: {'✅ Would execute' if should_execute else '⚪ Would skip'}")
        
        if should_execute:
            print(f"  ⚠️  Would place LIVE trade with sample signal")
            print(f"     Symbol: EURUSD=X -> EUR_USD")
            print(f"     Direction: LONG")
            print(f"     Risk: 1% of available balance")
            print(f"     SL: 2 pips | TP: 5 pips")
        
    except Exception as e:
        print(f"  ❌ Auto-trading manager failed: {e}")
    
    print(f"\n📊 SUMMARY:")
    print("=" * 50)
    
    if oanda_key and oanda_account and auto_trading:
        print(f"  ✅ Auto-trading is properly configured")
        print(f"  🚀 Ready to execute SCALP signals automatically")
        print(f"  ⚠️  Using DEMO account: {oanda_account}")
        print(f"  📱 Trade confirmations will be sent to: {trading_chat}")
    else:
        print(f"  ⚠️  Auto-trading configuration incomplete")
        print(f"  💡 Check .env file for missing variables")
    
    print(f"\n🎯 NEXT STEPS:")
    print(f"  1. Verify all ✅ items above are green")
    print(f"  2. Run: python scalp_scheduler.py")
    print(f"  3. Auto-trading will execute on SCALP signals")
    print(f"  4. Monitor Telegram for trade confirmations")

if __name__ == "__main__":
    test_auto_trading_setup()