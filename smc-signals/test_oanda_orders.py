#!/usr/bin/env python3
"""
Test OANDA order placement to debug order failures
"""

from smc_signals.trading.oanda_trading import OandaTradingClient
import json
import traceback

def test_oanda_connection():
    print("=== Testing OANDA Connection ===")
    client = OandaTradingClient()
    
    # Test account connection
    account = client.get_account_details()
    if not account:
        print("❌ Failed to connect to OANDA account")
        return None
    
    print(f"✅ Connected to OANDA account: {client.account_id}")
    print(f"Balance: ${account['available_balance']:.2f}")
    print(f"Margin Available: ${account.get('margin_available', account.get('marginAvailable', 'N/A'))}")
    print(f"Currency: {account['currency']}")
    
    return client

def test_price_fetch(client):
    print("\n=== Testing Price Fetch ===")
    
    # Test getting current EUR_USD prices
    prices = client.get_current_prices('EUR_USD')
    if prices:
        print(f"✅ Current EUR_USD: Bid={prices['bid']:.5f}, Ask={prices['ask']:.5f}, Spread={((prices['ask'] - prices['bid']) * 10000):.1f} pips")
        return prices
    else:
        print("❌ Failed to get current prices")
        return None

def test_market_order(client):
    print("\n=== Testing Market Order Creation ===")
    
    # Create a very small test signal
    test_signal = {
        'symbol': 'EURUSD=X',
        'direction': 'LONG',
        'sl_pips': 25,  # Use our new SL distance
        'tp_pips': 50   # Use our new TP distance
    }
    
    print(f"Testing signal: {test_signal}")
    
    try:
        # Try to place order
        result = client.place_market_order(test_signal)
        
        if result:
            print("✅ Order placement successful!")
            print(f"Result: {json.dumps(result, indent=2)}")
            
            # Check if it's a success or failure
            if result.get('success'):
                print(f"🎯 Trade ID: {result.get('trade_id')}")
                print(f"📊 Instrument: {result.get('instrument')}")
                print(f"💰 Units: {result.get('units')}")
                print(f"📈 Entry: {result.get('entry_price'):.5f}")
                print(f"🛑 SL: {result.get('sl_price'):.5f}")
                print(f"🎯 TP: {result.get('tp_price'):.5f}")
            else:
                print(f"❌ Order failed: {result.get('error')}")
                print(f"Details: {result.get('details', 'No details')}")
        else:
            print("❌ Order placement failed - result is None")
            
    except Exception as e:
        print(f"❌ Exception during order placement: {e}")
        traceback.print_exc()

def check_recent_orders(client):
    print("\n=== Checking Recent Orders/Transactions ===")
    
    try:
        import requests
        
        # Get recent transactions
        url = f"{client.base_url}/v3/accounts/{client.account_id}/transactions"
        params = {
            'count': 10,
            'type': 'ORDER_FILL,ORDER_CREATE,ORDER_REJECT'
        }
        
        response = requests.get(url, headers=client.headers, params=params, timeout=10)
        
        if response.status_code == 200:
            transactions = response.json().get('transactions', [])
            print(f"Found {len(transactions)} recent transactions:")
            
            for i, tx in enumerate(transactions):
                print(f"  {i+1}. {tx.get('time', 'N/A')}: {tx.get('type', 'N/A')}")
                print(f"     Reason: {tx.get('reason', 'N/A')}")
                if 'instrument' in tx:
                    print(f"     Instrument: {tx.get('instrument')} Units: {tx.get('units', 'N/A')}")
                if tx.get('type') == 'ORDER_REJECT':
                    print(f"     ❌ REJECT REASON: {tx.get('rejectReason', 'Unknown')}")
                print()
        else:
            print(f"❌ Failed to get transactions: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error checking transactions: {e}")

if __name__ == "__main__":
    try:
        # Test connection
        client = test_oanda_connection()
        if not client:
            exit(1)
        
        # Test price fetch
        prices = test_price_fetch(client)
        if not prices:
            exit(1)
        
        # Check recent orders first
        check_recent_orders(client)
        
        # Test market order
        test_market_order(client)
        
        # Check orders again after our test
        check_recent_orders(client)
        
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        traceback.print_exc()