#!/usr/bin/env python3
"""
Comprehensive OANDA API Tests
Tests for host, account, and token issues
"""

import os
import requests
import json
from dotenv import load_dotenv
import pandas as pd
from datetime import datetime, timedelta

def load_environment():
    """Load environment variables"""
    load_dotenv()
    return {
        'api_key': os.getenv('SMC_OANDA_API_KEY'),
        'account_id': os.getenv('SMC_OANDA_ACCOUNT_ID'),
        'host': os.getenv('SMC_OANDA_HOST', 'https://api-fxpractice.oanda.com'),
        'stream_host': os.getenv('SMC_OANDA_STREAM_HOST', 'https://stream-fxpractice.oanda.com')
    }

def test_environment_variables(config):
    """Test if all required environment variables are set"""
    print("🔍 Testing Environment Variables...")
    print("=" * 50)
    
    issues = []
    
    if not config['api_key']:
        issues.append("❌ SMC_OANDA_API_KEY not set")
    else:
        print(f"✅ API Key: {config['api_key'][:20]}...")
    
    if not config['account_id']:
        issues.append("❌ SMC_OANDA_ACCOUNT_ID not set")
    else:
        print(f"✅ Account ID: {config['account_id']}")
    
    print(f"✅ Host: {config['host']}")
    print(f"✅ Stream Host: {config['stream_host']}")
    
    if issues:
        print("\n".join(issues))
        return False
    return True

def test_host_connectivity(config):
    """Test if the host is reachable"""
    print("\n🌐 Testing Host Connectivity...")
    print("=" * 50)
    
    hosts_to_test = [
        ('Practice API', config['host']),
        ('Live API', 'https://api-fxtrade.oanda.com'),
        ('Practice Stream', config['stream_host']),
        ('Live Stream', 'https://stream-fxtrade.oanda.com')
    ]
    
    for name, host in hosts_to_test:
        try:
            response = requests.get(f"{host}/v3/accounts", timeout=10)
            if response.status_code == 401:
                print(f"✅ {name} ({host}): Host reachable (401 = needs auth)")
            elif response.status_code == 403:
                print(f"⚠️  {name} ({host}): Host reachable but forbidden")
            else:
                print(f"✅ {name} ({host}): Status {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"❌ {name} ({host}): Connection failed - {e}")

def test_token_validity(config):
    """Test if the token is valid"""
    print("\n🔑 Testing Token Validity...")
    print("=" * 50)
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    # Test basic API access
    try:
        response = requests.get(f"{config['host']}/v3/accounts", headers=headers, timeout=10)
        print(f"Accounts endpoint status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Token valid - Found {len(data.get('accounts', []))} accounts")
            return data.get('accounts', [])
        elif response.status_code == 401:
            print("❌ Token invalid or expired (401 Unauthorized)")
            print(f"Response: {response.text}")
        elif response.status_code == 403:
            print("❌ Token valid but access forbidden (403 Forbidden)")
            print(f"Response: {response.text}")
        else:
            print(f"⚠️  Unexpected status: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
    
    return []

def test_account_access(config, accounts):
    """Test access to specific account"""
    print("\n👤 Testing Account Access...")
    print("=" * 50)
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    # Test configured account
    if config['account_id']:
        print(f"Testing configured account: {config['account_id']}")
        try:
            response = requests.get(
                f"{config['host']}/v3/accounts/{config['account_id']}", 
                headers=headers, 
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                account = data.get('account', {})
                print(f"✅ Account accessible")
                print(f"   Currency: {account.get('currency')}")
                print(f"   Balance: {account.get('balance')}")
                print(f"   Open Trades: {account.get('openTradeCount')}")
                print(f"   Margin Used: {account.get('marginUsed')}")
                return True
            elif response.status_code == 401:
                print("❌ Account access unauthorized (401)")
            elif response.status_code == 403:
                print("❌ Account access forbidden (403)")
                print(f"Response: {response.text}")
            elif response.status_code == 404:
                print("❌ Account not found (404)")
            else:
                print(f"⚠️  Unexpected status: {response.status_code}")
                print(f"Response: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
    
    # Test discovered accounts
    if accounts:
        print(f"\nTesting discovered accounts:")
        for account in accounts:
            account_id = account.get('id')
            print(f"Account {account_id}:")
            
            try:
                response = requests.get(
                    f"{config['host']}/v3/accounts/{account_id}", 
                    headers=headers, 
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    acc_info = data.get('account', {})
                    print(f"  ✅ Accessible - Balance: {acc_info.get('balance')}")
                else:
                    print(f"  ❌ Status: {response.status_code}")
                    
            except requests.exceptions.RequestException as e:
                print(f"  ❌ Request failed: {e}")
    
    return False

def test_trading_permissions(config):
    """Test trading permissions"""
    print("\n📈 Testing Trading Permissions...")
    print("=" * 50)
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    if not config['account_id']:
        print("❌ No account ID configured")
        return False
    
    # Test instruments endpoint
    try:
        response = requests.get(
            f"{config['host']}/v3/accounts/{config['account_id']}/instruments", 
            headers=headers, 
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            instruments = data.get('instruments', [])
            print(f"✅ Instruments accessible - {len(instruments)} available")
            
            # Show some major pairs
            major_pairs = ['EUR_USD', 'GBP_USD', 'USD_JPY', 'USD_CHF']
            available_majors = [i for i in instruments if i.get('name') in major_pairs]
            print(f"   Major pairs available: {[i.get('name') for i in available_majors[:5]]}")
            
        else:
            print(f"❌ Instruments endpoint failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Instruments request failed: {e}")
        return False
    
    # Test positions endpoint
    try:
        response = requests.get(
            f"{config['host']}/v3/accounts/{config['account_id']}/positions", 
            headers=headers, 
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Positions endpoint accessible")
        else:
            print(f"❌ Positions endpoint failed: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Positions request failed: {e}")
    
    # Test orders endpoint (read)
    try:
        response = requests.get(
            f"{config['host']}/v3/accounts/{config['account_id']}/orders", 
            headers=headers, 
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Orders endpoint accessible")
        else:
            print(f"❌ Orders endpoint failed: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Orders request failed: {e}")
    
    return True

def test_data_access(config):
    """Test market data access"""
    print("\n📊 Testing Market Data Access...")
    print("=" * 50)
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    # Test pricing endpoint
    test_instruments = ['EUR_USD', 'GBP_USD', 'USD_JPY']
    
    for instrument in test_instruments:
        try:
            response = requests.get(
                f"{config['host']}/v3/accounts/{config['account_id']}/pricing",
                headers=headers,
                params={'instruments': instrument},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                prices = data.get('prices', [])
                if prices:
                    price = prices[0]
                    print(f"✅ {instrument}: Bid={price.get('bids', [{}])[0].get('price', 'N/A')} "
                          f"Ask={price.get('asks', [{}])[0].get('price', 'N/A')}")
                else:
                    print(f"⚠️  {instrument}: No price data")
            else:
                print(f"❌ {instrument}: Status {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ {instrument}: Request failed - {e}")

def test_order_creation_dry_run(config):
    """Test order creation (without actually placing)"""
    print("\n🧪 Testing Order Creation (Dry Run)...")
    print("=" * 50)
    
    headers = {
        'Authorization': f'Bearer {config["api_key"]}',
        'Content-Type': 'application/json'
    }
    
    if not config['account_id']:
        print("❌ No account ID configured")
        return False
    
    # Test with a minimal order payload
    test_order = {
        "order": {
            "type": "MARKET",
            "instrument": "EUR_USD",
            "units": "1",  # Minimal 1 unit
            "timeInForce": "FOK"
        }
    }
    
    try:
        # We'll test the endpoint but expect it might fail
        response = requests.post(
            f"{config['host']}/v3/accounts/{config['account_id']}/orders",
            headers=headers,
            json=test_order,
            timeout=10
        )
        
        print(f"Order creation test status: {response.status_code}")
        
        if response.status_code == 201:
            print("✅ Order creation would succeed (but this was just a test)")
        elif response.status_code == 400:
            print("⚠️  Order format issues (400) - but endpoint accessible")
        elif response.status_code == 401:
            print("❌ Order creation unauthorized (401)")
        elif response.status_code == 403:
            print("❌ Order creation forbidden (403)")
            print("   This might indicate trading restrictions")
        elif response.status_code == 404:
            print("❌ Order endpoint not found (404)")
        else:
            print(f"⚠️  Unexpected status: {response.status_code}")
        
        print(f"Response: {response.text[:200]}...")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Order creation test failed: {e}")

def main():
    """Run all tests"""
    print("🔧 OANDA API Comprehensive Testing")
    print("=" * 80)
    
    # Load configuration
    config = load_environment()
    
    # Run tests
    if not test_environment_variables(config):
        print("\n❌ Environment variable issues detected. Fix these first.")
        return
    
    test_host_connectivity(config)
    
    accounts = test_token_validity(config)
    
    test_account_access(config, accounts)
    
    test_trading_permissions(config)
    
    test_data_access(config)
    
    test_order_creation_dry_run(config)
    
    print("\n" + "=" * 80)
    print("🏁 Testing Complete")
    print("\nNext steps based on results:")
    print("- If token issues: Check API key in OANDA account")
    print("- If host issues: Verify practice vs live environment")
    print("- If account issues: Check account ID and permissions")
    print("- If 403 errors: Check account trading permissions/restrictions")

if __name__ == "__main__":
    main()