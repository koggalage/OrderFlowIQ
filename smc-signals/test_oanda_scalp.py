"""Test OANDA integration for SCALP signals."""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smc_signals.config import get_settings
from smc_signals.data.unified_fetch import test_data_source_connection, fetch_unified_data
from smc_signals.scalp.generator import ScalpSignalGenerator
from datetime import datetime, timedelta

def test_oanda_connection():
    """Test OANDA API connection."""
    print("🔍 Testing OANDA Connection...")
    
    settings = get_settings()
    print(f"Data source: {settings.data_source}")
    print(f"OANDA Account ID: {settings.oanda_account_id}")
    print(f"OANDA API Key: {'***' if settings.oanda_api_key else 'NOT SET'}")
    print(f"OANDA Base URL: {settings.oanda_base_url}")
    
    # Test connection
    success = test_data_source_connection()
    if success:
        print("✅ OANDA connection successful!")
    else:
        print("❌ OANDA connection failed!")
        return False
    
    return True

def test_oanda_data_fetch():
    """Test fetching data from OANDA."""
    print("\n🔍 Testing OANDA Data Fetch...")
    
    symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X']
    timeframes = ['15m', '1h']
    
    for symbol in symbols:
        for timeframe in timeframes:
            try:
                print(f"  Fetching {symbol} {timeframe}...")
                
                start_date = datetime.now() - timedelta(days=7)
                df = fetch_unified_data(
                    symbol=symbol,
                    interval=timeframe,
                    start_date=start_date,
                    lookback_days=7
                )
                
                if df is not None and len(df) > 0:
                    print(f"    ✅ {len(df)} bars fetched")
                    print(f"    Latest: {df.iloc[-1]['close']:.5f}")
                else:
                    print(f"    ❌ No data returned")
                    
            except Exception as e:
                print(f"    ❌ Error: {e}")

def test_scalp_with_oanda():
    """Test SCALP signal generation with OANDA data."""
    print("\n🔍 Testing SCALP Signal Generation with OANDA...")
    
    try:
        config = get_settings()
        generator = ScalpSignalGenerator(config)
        
        # Test with EUR/USD only for speed
        test_symbols = ['EURUSD=X']
        
        print(f"  Generating signals for {test_symbols}...")
        signals = generator.generate_signals(symbols=test_symbols, min_confidence=0.5)
        
        print(f"  ✅ Generated {len(signals)} SCALP signals")
        
        # Show first few signals
        for i, signal in enumerate(signals[:3]):
            print(f"    Signal {i+1}: {signal['symbol']} {signal['direction']} - {signal['confidence']:.1f}%")
            print(f"      Entry: {signal['entry_price']:.5f}, SL: {signal['stop_loss']:.5f}, TP: {signal['take_profit']:.5f}")
            print(f"      Pattern: {signal.get('pattern', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ SCALP generation failed: {e}")
        return False

def main():
    """Run all OANDA integration tests."""
    print("🚀 OANDA Integration Test for SCALP Signals")
    print("=" * 50)
    
    # Set API key directly for testing
    os.environ['SMC_OANDA_API_KEY'] = '42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8'
    
    # Check if API key is set
    if not os.environ.get('SMC_OANDA_API_KEY'):
        print("⚠️  OANDA API key not set in environment!")
        print("   Please set SMC_OANDA_API_KEY environment variable")
        return
    
    # Test 1: Connection
    if not test_oanda_connection():
        print("\n❌ Connection test failed - stopping here")
        return
    
    # Test 2: Data fetching
    test_oanda_data_fetch()
    
    # Test 3: SCALP signal generation
    test_scalp_with_oanda()
    
    print("\n🎉 OANDA integration test completed!")

if __name__ == "__main__":
    main()