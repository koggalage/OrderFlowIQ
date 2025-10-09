"""Debug OANDA API calls directly."""
import requests

def debug_oanda_api():
    """Debug OANDA API calls to understand the errors."""
    api_key = "42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8"
    base_url = "https://api-fxpractice.oanda.com"
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    print("🔍 Debugging OANDA API calls...")
    
    # Test different parameter combinations
    test_cases = [
        {
            'name': 'Small count only',
            'params': {
                'granularity': 'H1',
                'count': 5,
                'price': 'M'
            }
        },
        {
            'name': 'No includeFirst',
            'params': {
                'granularity': 'H1',
                'count': 5,
                'price': 'M'
            }
        },
        {
            'name': 'Different price format',
            'params': {
                'granularity': 'H1',
                'count': 5,
                'price': 'MBA'  # Mid, Bid, Ask
            }
        },
        {
            'name': 'Very small count',
            'params': {
                'granularity': 'H1',
                'count': 1,
                'price': 'M'
            }
        }
    ]
    
    symbol = "EUR_USD"
    
    for test_case in test_cases:
        print(f"\n  Testing: {test_case['name']}")
        url = f"{base_url}/v3/instruments/{symbol}/candles"
        
        try:
            response = requests.get(url, headers=headers, params=test_case['params'], timeout=10)
            
            print(f"    Status: {response.status_code}")
            print(f"    URL: {response.url}")
            
            if response.status_code == 200:
                data = response.json()
                candles = data.get('candles', [])
                print(f"    ✅ Success: {len(candles)} candles")
                if candles:
                    print(f"    Latest: {candles[-1].get('mid', {}).get('c', 'N/A')}")
            else:
                print(f"    ❌ Error: {response.text}")
                
        except Exception as e:
            print(f"    ❌ Exception: {e}")

if __name__ == "__main__":
    debug_oanda_api()