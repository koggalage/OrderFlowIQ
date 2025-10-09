"""Quick test of OANDA data fetching with conservative limits."""
import os

# Set API key
os.environ['SMC_OANDA_API_KEY'] = '42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8'

from smc_signals.data.unified_fetch import fetch_unified_data
from datetime import datetime, timedelta

def test_oanda_fetch():
    """Test OANDA data fetching with small counts."""
    print("🔍 Testing OANDA Data Fetching with Conservative Limits...")
    
    # Test with different timeframes and small lookback
    test_cases = [
        ('EURUSD=X', '1h', 2),   # 2 days of hourly data
        ('GBPUSD=X', '15m', 1),  # 1 day of 15min data  
        ('USDJPY=X', '1h', 1),   # 1 day of hourly data
    ]
    
    for symbol, timeframe, lookback_days in test_cases:
        try:
            print(f"\n  Testing {symbol} {timeframe} ({lookback_days} days)...")
            
            start_date = datetime.now() - timedelta(days=lookback_days)
            df = fetch_unified_data(
                symbol=symbol,
                interval=timeframe,
                start_date=start_date,
                lookback_days=lookback_days
            )
            
            if df is not None and len(df) > 0:
                print(f"    ✅ Success: {len(df)} bars fetched")
                print(f"    Latest price: {df.iloc[-1]['close']:.5f}")
                print(f"    Time range: {df.index[0]} to {df.index[-1]}")
            else:
                print(f"    ❌ Failed: No data returned")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")

if __name__ == "__main__":
    test_oanda_fetch()