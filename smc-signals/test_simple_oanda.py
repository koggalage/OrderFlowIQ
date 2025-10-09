"""Simple OANDA API test for web API token."""
import os
import requests

# Set API key directly for testing
os.environ['SMC_OANDA_API_KEY'] = '42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8'

def test_oanda_web_token():
    """Test OANDA web API token directly."""
    api_key = "42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8"
    base_url = "https://api-fxpractice.oanda.com"
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    print("🔍 Testing OANDA Web API Token...")
    print(f"Base URL: {base_url}")
    
    try:
        # Test 1: Get candle data for EUR_USD (most basic test)
        print("\n1. Testing EUR_USD candle data...")
        symbol = "EUR_USD"
        url = f"{base_url}/v3/instruments/{symbol}/candles"
        params = {
            'granularity': 'H1',
            'count': 5,
            'price': 'M'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ EUR/USD candle data successful!")
            data = response.json()
            candles = data.get('candles', [])
            print(f"   Retrieved {len(candles)} candles for {symbol}")
            if candles:
                latest = candles[-1]
                mid = latest.get('mid', {})
                print(f"   Latest EUR/USD price: {mid.get('c', 'N/A')}")
                print(f"   Time: {latest.get('time', 'N/A')}")
        else:
            print(f"❌ EUR/USD candle data failed: {response.text}")
            return False
        
        # Test 2: Try GBP_USD
        print("\n2. Testing GBP_USD data...")
        symbol = "GBP_USD"
        url = f"{base_url}/v3/instruments/{symbol}/candles"
        params = {
            'granularity': 'M15',
            'count': 3,
            'price': 'M'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ GBP/USD data successful!")
            data = response.json()
            candles = data.get('candles', [])
            if candles:
                latest = candles[-1]
                mid = latest.get('mid', {})
                print(f"   Latest GBP/USD price: {mid.get('c', 'N/A')}")
        else:
            print(f"❌ GBP/USD data failed: {response.text}")
        
        # Test 3: Try USD_JPY
        print("\n3. Testing USD_JPY data...")
        symbol = "USD_JPY"
        url = f"{base_url}/v3/instruments/{symbol}/candles"
        params = {
            'granularity': 'M30',
            'count': 2,
            'price': 'M'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ USD/JPY data successful!")
            data = response.json()
            candles = data.get('candles', [])
            if candles:
                latest = candles[-1]
                mid = latest.get('mid', {})
                print(f"   Latest USD/JPY price: {mid.get('c', 'N/A')}")
        else:
            print(f"❌ USD/JPY data failed: {response.text}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    if test_oanda_web_token():
        print("\n🎉 OANDA Web API Token is working correctly!")
    else:
        print("\n❌ OANDA Web API Token test failed!")