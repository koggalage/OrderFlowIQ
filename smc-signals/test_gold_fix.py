#!/usr/bin/env python3
"""
Test updated Gold trading with proper position sizing
"""
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smc_signals.trading.oanda_trading import OandaTradingClient
from smc_signals.config import get_settings

def test_gold_trading():
    print("🥇 Testing Updated Gold Trading")
    print("=" * 50)
    
    try:
        config = get_settings()
        client = OandaTradingClient(config.oanda_account_id, config.oanda_api_key, config.oanda_base_url)
        
        # Test Gold signal
        gold_signal = {
            'symbol': 'XAUUSD=X',
            'direction': 'LONG',
            'entry_price': 4054.00,  # Current Gold price
            'sl_pips': 5.0,  # $5 stop loss
            'tp_pips': 10.0,  # $10 take profit
            'confidence': 0.85,
            'pattern': 'TEST_GOLD'
        }
        
        print("📊 Testing Gold signal:")
        print(f"   Symbol: {gold_signal['symbol']}")
        print(f"   Direction: {gold_signal['direction']}")
        print(f"   SL: ${gold_signal['sl_pips']}")
        print(f"   TP: ${gold_signal['tp_pips']}")
        
        # Get account details first
        account = client.get_account_details()
        if account:
            print(f"\n💰 Account Status:")
            print(f"   Balance: ${account['balance']:,.2f}")
            print(f"   Available Balance: ${account['available_balance']:,.2f}")
            print(f"   Open Trades: {account['open_trades']}")
        
        # Test order placement
        print(f"\n🚀 Attempting Gold order placement...")
        result = client.place_market_order(gold_signal)
        
        if result and result.get('success'):
            print("✅ SUCCESS! Gold order placed successfully")
            print(f"   Trade ID: {result.get('trade_id')}")
            print(f"   Units: {result.get('units')}")
            print(f"   Entry: ${result.get('entry_price'):.2f}")
            print(f"   SL: ${result.get('sl_price'):.2f}")
            print(f"   TP: ${result.get('tp_price'):.2f}")
        else:
            print("❌ FAILED! Order placement unsuccessful")
            if result:
                print(f"   Error: {result.get('error', 'Unknown error')}")
                print(f"   Details: {result.get('details', 'No details')}")
            
    except Exception as e:
        print(f"❌ Exception occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_gold_trading()