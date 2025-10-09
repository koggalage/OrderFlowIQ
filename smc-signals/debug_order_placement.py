#!/usr/bin/env python3
"""
Detailed OANDA order placement debugging
"""

import os
import sys
import traceback
import json
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(__file__))

def debug_order_placement():
    """Debug order placement step by step."""
    print("🔍 DETAILED OANDA ORDER PLACEMENT DEBUG")
    print("=" * 60)
    
    try:
        from smc_signals.trading.oanda_trading import OandaTradingClient
        from smc_signals.config import get_settings
        
        config = get_settings()
        
        print("📋 CONFIGURATION:")
        print(f"   Account ID: {config.oanda_account_id}")
        print(f"   Base URL: {config.oanda_base_url}")
        print(f"   API Key: {config.oanda_api_key[:15]}...")
        
        client = OandaTradingClient(
            account_id=config.oanda_account_id,
            api_key=config.oanda_api_key,
            base_url=config.oanda_base_url
        )
        
        # Test 1: Account details
        print(f"\n📊 STEP 1: ACCOUNT DETAILS")
        account = client.get_account_details()
        if account:
            print(f"   ✅ Balance: ${account['balance']:,.2f}")
            print(f"   ✅ Available: ${account['available_balance']:,.2f}")
            print(f"   ✅ Currency: {account['currency']}")
            print(f"   ✅ Open Trades: {account['open_trades']}")
        else:
            print(f"   ❌ Failed to get account details")
            return False
        
        # Test 2: Current prices
        print(f"\n💰 STEP 2: CURRENT PRICES")
        prices = client.get_current_prices('EUR_USD')
        if prices:
            print(f"   ✅ Bid: {prices['bid']:.5f}")
            print(f"   ✅ Ask: {prices['ask']:.5f}")
            print(f"   ✅ Spread: {(prices['ask'] - prices['bid'])*10000:.1f} pips")
        else:
            print(f"   ❌ Failed to get prices")
            return False
        
        # Test 3: Position size calculation
        print(f"\n📏 STEP 3: POSITION SIZE CALCULATION")
        units = client.calculate_position_size(
            'EUR_USD', 'LONG', prices['ask'], account['available_balance'], sl_pips=20
        )
        print(f"   Calculated units: {units}")
        
        if units == 0:
            print(f"   ❌ Position size calculation failed")
            return False
        
        # Test 4: Create order data manually
        print(f"\n🛠️ STEP 4: ORDER DATA CONSTRUCTION")
        
        direction = 'LONG'
        entry_price = prices['ask']
        pip_size = 0.0001
        sl_price = entry_price - (20 * pip_size)  # 20 pips SL
        tp_price = entry_price + (40 * pip_size)  # 40 pips TP
        
        order_data = {
            "order": {
                "type": "MARKET",
                "instrument": "EUR_USD",
                "units": str(units),
                "timeInForce": "FOK",
                "positionFill": "DEFAULT",
                "stopLossOnFill": {
                    "price": f"{sl_price:.5f}",
                    "triggerMode": "TOP_OF_BOOK"
                },
                "takeProfitOnFill": {
                    "price": f"{tp_price:.5f}"
                }
            }
        }
        
        print(f"   Order Data:")
        print(f"   {json.dumps(order_data, indent=6)}")
        
        # Test 5: Manual API call
        print(f"\n🚀 STEP 5: MANUAL API CALL")
        import requests
        
        url = f"{client.base_url}/v3/accounts/{client.account_id}/orders"
        headers = {
            'Authorization': f'Bearer {client.api_key}',
            'Content-Type': 'application/json'
        }
        
        print(f"   URL: {url}")
        print(f"   Headers: Authorization: Bearer {client.api_key[:15]}...")
        
        # Make the request
        try:
            response = requests.post(url, headers=headers, json=order_data, timeout=15)
            
            print(f"\n📡 RESPONSE:")
            print(f"   Status Code: {response.status_code}")
            print(f"   Headers: {dict(response.headers)}")
            
            if response.status_code == 201:
                result = response.json()
                print(f"   ✅ SUCCESS! Response:")
                print(f"   {json.dumps(result, indent=6)}")
                
                # Check for trade ID
                order_fill = result.get('orderFillTransaction', {})
                trade_id = order_fill.get('tradeID') or order_fill.get('id')
                
                if trade_id:
                    print(f"   🎯 Trade ID: {trade_id}")
                else:
                    print(f"   ⚠️ No trade ID found in response")
                
            else:
                print(f"   ❌ FAILED! Response:")
                try:
                    error_data = response.json()
                    print(f"   {json.dumps(error_data, indent=6)}")
                except:
                    print(f"   Raw text: {response.text}")
                    
        except Exception as e:
            print(f"   ❌ Request failed: {e}")
            traceback.print_exc()
            return False
        
        # Test 6: Check open trades after order
        print(f"\n🔍 STEP 6: CHECK OPEN TRADES AFTER ORDER")
        import time
        time.sleep(2)  # Wait a bit
        
        trades = client.get_open_trades()
        print(f"   Open trades: {len(trades)}")
        
        if trades:
            for i, trade in enumerate(trades):
                print(f"   Trade {i+1}: {trade}")
        else:
            print(f"   ⚠️ No open trades found")
        
        return True
        
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    debug_order_placement()