#!/usr/bin/env python3
"""
Test actual order placement to diagnose failures
"""

import os
import sys
import traceback
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(__file__))

def test_order_placement():
    """Test actual order placement to see failure details."""
    print("🚀 TESTING ACTUAL ORDER PLACEMENT")
    print("=" * 50)
    
    try:
        from smc_signals.config import get_settings
        from smc_signals.trading.auto_trading import AutoTradingManager
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Create realistic test signal
        test_signal = {
            'id': f'DIAGNOSTIC_{int(datetime.now().timestamp())}',
            'signal_id': f'DIAGNOSTIC_{int(datetime.now().timestamp())}',
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.16300,  # Realistic price
            'stop_loss': 1.16100,    # 20 pips SL
            'take_profit': 1.16800,  # 50 pips TP  
            'signal_type': 'SCALP',
            'confidence': 85,
            'pattern': 'diagnostic_test',
            'timestamp': datetime.now().isoformat()
        }
        
        print("📊 DIAGNOSTIC SIGNAL:")
        print(f"   Symbol: {test_signal['symbol']}")
        print(f"   Direction: {test_signal['direction']}")
        print(f"   Entry: {test_signal['entry_price']}")
        print(f"   SL: {test_signal['stop_loss']}")
        print(f"   TP: {test_signal['take_profit']}")
        
        # Test OANDA client directly first
        print(f"\n🔍 TESTING OANDA CLIENT:")
        oanda_client = auto_trader.trading_client
        
        # Test account details
        account_details = oanda_client.get_account_details()
        if account_details:
            print(f"   ✅ Account Details Retrieved:")
            print(f"      Balance: ${account_details.get('balance', 0):,.2f}")
            print(f"      Available: ${account_details.get('available_balance', 0):,.2f}")
            print(f"      Open Trades: {account_details.get('open_trades', 0)}")
        else:
            print(f"   ❌ Failed to get account details")
            return False
        
        # Test current prices
        print(f"\n💰 TESTING PRICE FEED:")
        prices = oanda_client.get_current_prices('EUR_USD')
        if prices:
            print(f"   ✅ Current Prices:")
            print(f"      Bid: {prices.get('bid', 0):.5f}")
            print(f"      Ask: {prices.get('ask', 0):.5f}")
            print(f"      Spread: {(prices.get('ask', 0) - prices.get('bid', 0))*10000:.1f} pips")
        else:
            print(f"   ❌ Failed to get current prices")
            return False
        
        # Test position size calculation
        print(f"\n📏 TESTING POSITION SIZE:")
        units = oanda_client.calculate_position_size(
            'EUR_USD', 'LONG', prices['ask'], account_details['available_balance'], sl_pips=20
        )
        print(f"   Calculated Units: {units}")
        if units == 0:
            print(f"   ❌ Position size calculation failed")
            return False
        
        # Now test actual order placement
        print(f"\n⚡ EXECUTING LIVE ORDER:")
        print(f"   ⚠️  THIS WILL PLACE A REAL ORDER!")
        
        result = auto_trader.execute_signal(test_signal)
        
        if result and result.get('success'):
            print(f"   ✅ ORDER SUCCESS!")
            print(f"      Trade ID: {result.get('trade_id')}")
            print(f"      Entry Price: {result.get('entry_price')}")
            print(f"      Units: {result.get('units')}")
        else:
            print(f"   ❌ ORDER FAILED!")
            if result:
                print(f"      Error: {result.get('error', 'Unknown error')}")
                print(f"      Details: {result.get('details', 'No details')}")
            else:
                print(f"      No result returned")
        
        return True
        
    except Exception as e:
        print(f"❌ Order placement test failed: {e}")
        traceback.print_exc()
        return False

def test_oanda_direct():
    """Test OANDA API directly."""
    print(f"\n🔗 TESTING OANDA API DIRECTLY")
    print("=" * 50)
    
    try:
        from smc_signals.trading.oanda_trading import OandaTradingClient
        from smc_signals.config import get_settings
        
        config = get_settings()
        
        client = OandaTradingClient(
            account_id=config.oanda_account_id,
            api_key=config.oanda_api_key,
            base_url=config.oanda_base_url
        )
        
        print(f"📋 CLIENT CONFIG:")
        print(f"   Account ID: {client.account_id}")
        print(f"   Base URL: {client.base_url}")
        print(f"   API Key: {client.api_key[:10]}...")
        
        # Test simple market order
        test_signal = {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'id': 'DIRECT_TEST'
        }
        
        print(f"\n🎯 PLACING DIRECT ORDER:")
        result = client.place_market_order(test_signal)
        
        if result and result.get('success'):
            print(f"   ✅ DIRECT ORDER SUCCESS!")
            print(f"      Trade ID: {result.get('trade_id')}")
        else:
            print(f"   ❌ DIRECT ORDER FAILED!")
            if result:
                print(f"      Error: {result.get('error')}")
                print(f"      Details: {result.get('details')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Direct OANDA test failed: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 ORDER PLACEMENT DIAGNOSTICS")
    print("=" * 60)
    
    # First test basic setup
    test_order_placement()
    
    # Then test OANDA directly
    test_oanda_direct()
    
    print(f"\n" + "=" * 60)
    print("⚠️  Check above for specific error details")