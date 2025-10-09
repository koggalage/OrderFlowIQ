#!/usr/bin/env python3
"""
Quick verification test after account fix
"""

import os
import requests
from dotenv import load_dotenv

def test_fixed_account():
    """Test the corrected account configuration"""
    load_dotenv()
    
    config = {
        'api_key': os.getenv('SMC_OANDA_API_KEY'),
        'account_id': os.getenv('SMC_OANDA_ACCOUNT_ID'),
        'host': os.getenv('SMC_OANDA_HOST', 'https://api-fxpractice.oanda.com')
    }
    
    print("🧪 Testing Fixed Configuration")
    print("=" * 40)
    print(f"Account ID: {config['account_id']}")
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    # Test account access
    try:
        response = requests.get(
            f"{config['host']}/v3/accounts/{config['account_id']}", 
            headers=headers, 
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            account = data.get('account', {})
            print(f"✅ Account accessible!")
            print(f"   Balance: {account.get('balance')}")
            print(f"   Currency: {account.get('currency')}")
            print(f"   Open Trades: {account.get('openTradeCount')}")
            
            # Test instruments
            response = requests.get(
                f"{config['host']}/v3/accounts/{config['account_id']}/instruments", 
                headers=headers, 
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                instruments = data.get('instruments', [])
                print(f"✅ Instruments: {len(instruments)} available")
                
                # Test pricing
                response = requests.get(
                    f"{config['host']}/v3/accounts/{config['account_id']}/pricing",
                    headers=headers,
                    params={'instruments': 'EUR_USD'},
                    timeout=10
                )
                
                if response.status_code == 200:
                    print("✅ Pricing data accessible")
                    return True
                else:
                    print(f"❌ Pricing failed: {response.status_code}")
            else:
                print(f"❌ Instruments failed: {response.status_code}")
        else:
            print(f"❌ Account access failed: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
    
    return False

if __name__ == "__main__":
    if test_fixed_account():
        print("\n🎉 Configuration fixed! OANDA API should work now.")
    else:
        print("\n❌ Issues still remain - check configuration.")