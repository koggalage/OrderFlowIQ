#!/usr/bin/env python3
"""
Test actual order placement with fixed configuration
"""

import os
import requests
from dotenv import load_dotenv

def test_order_placement():
    """Test placing a minimal order"""
    load_dotenv()
    
    config = {
        'api_key': os.getenv('SMC_OANDA_API_KEY'),
        'account_id': os.getenv('SMC_OANDA_ACCOUNT_ID'),
        'host': os.getenv('SMC_OANDA_HOST', 'https://api-fxpractice.oanda.com')
    }
    
    print("🚀 Testing Order Placement")
    print("=" * 40)
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    # Test with minimal order
    test_order = {
        "order": {
            "type": "MARKET",
            "instrument": "EUR_USD",
            "units": "10",  # Small test order
            "timeInForce": "FOK"
        }
    }
    
    print(f"Placing test order: {test_order}")
    
    try:
        response = requests.post(
            f"{config['host']}/v3/accounts/{config['account_id']}/orders",
            headers=headers,
            json=test_order,
            timeout=10
        )
        
        print(f"Order response status: {response.status_code}")
        
        if response.status_code == 201:
            data = response.json()
            print("✅ Order placed successfully!")
            
            # Get order details
            if 'orderCreateTransaction' in data:
                transaction = data['orderCreateTransaction']
                print(f"   Order ID: {transaction.get('id')}")
                print(f"   Instrument: {transaction.get('instrument')}")
                print(f"   Units: {transaction.get('units')}")
            
            # Get fill details if filled
            if 'orderFillTransaction' in data:
                fill = data['orderFillTransaction']
                print(f"   Fill Price: {fill.get('price')}")
                print(f"   Fill Time: {fill.get('time')}")
                
            return True
            
        elif response.status_code == 400:
            print("❌ Order rejected (400) - Bad request")
            print(f"Response: {response.text}")
        elif response.status_code == 401:
            print("❌ Order unauthorized (401)")
        elif response.status_code == 403:
            print("❌ Order forbidden (403)")
            print(f"Response: {response.text}")
        elif response.status_code == 404:
            print("❌ Order endpoint not found (404)")
        else:
            print(f"❌ Unexpected status: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Order request failed: {e}")
    
    return False

if __name__ == "__main__":
    if test_order_placement():
        print("\n🎉 Order placement working! Auto-trading should work now.")
    else:
        print("\n⚠️  Order placement issues - check account permissions.")