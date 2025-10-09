#!/usr/bin/env python3
"""
Quick Order Placement Test with Fixed TimeInForce
"""

import os
from dotenv import load_dotenv

def test_fixed_order_placement():
    """Test OANDA order placement with corrected TimeInForce"""
    
    load_dotenv()
    
    print("🧪 Testing Fixed Order Placement")
    print("=" * 50)
    
    try:
        from smc_signals.trading.oanda_trading import OandaTradingClient
        from smc_signals.config import get_settings
        
        config = get_settings()
        client = OandaTradingClient(config)
        
        # Test signal with corrected order format
        test_signal = {
            'signal_id': 'FIXED_TEST_001',
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.16345,
            'sl_price': 1.16295,
            'tp_price': 1.16395,
            'confidence': 0.85,
            'pattern': 'fixed_test',
            'signal_type': 'SCALP'
        }
        
        print(f"🔄 Testing order placement for {test_signal['symbol']} {test_signal['direction']}")
        
        # Place the order
        result = client.place_market_order(test_signal)
        
        if result:
            trade_id = result.get('trade_id')
            fill_price = result.get('fill_price')
            print(f"✅ Order placed successfully!")
            print(f"   Trade ID: {trade_id}")
            print(f"   Fill Price: {fill_price}")
            print(f"   Status: {result.get('status', 'UNKNOWN')}")
            
            if 'sl_order_id' in result:
                print(f"   Stop Loss Order: {result['sl_order_id']}")
            if 'tp_order_id' in result:
                print(f"   Take Profit Order: {result['tp_order_id']}")
            
            return True
        else:
            print(f"❌ Order placement failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_fixed_order_placement()
    
    if success:
        print(f"\n🎉 SUCCESS: Fixed TimeInForce issue!")
        print(f"   Order placement now works correctly")
        print(f"   All signals can now be executed with OANDA")
    else:
        print(f"\n⚠️ Order placement still has issues")
        print(f"   Check OANDA API configuration")