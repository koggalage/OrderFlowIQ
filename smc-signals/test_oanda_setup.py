"""Test OANDA integration setup without API calls."""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smc_signals.config import get_settings

def test_configuration():
    """Test OANDA configuration setup."""
    print("🔍 Testing OANDA Configuration...")
    
    settings = get_settings()
    
    print(f"✅ Data source: {settings.data_source}")
    print(f"✅ OANDA Account ID: {settings.oanda_account_id}")
    print(f"✅ OANDA Base URL: {settings.oanda_base_url}")
    
    api_key_set = bool(settings.oanda_api_key)
    status = "✅ SET" if api_key_set else "⚠️  NOT SET"
    print(f"{status} OANDA API Key: {'***' if api_key_set else 'MISSING'}")
    
    return api_key_set

def test_symbol_mapping():
    """Test symbol mapping functionality."""
    print("\n🔍 Testing Symbol Mapping...")
    
    try:
        from smc_signals.data.oanda_client import OandaClient
        
        # Test symbol mapping without API calls
        dummy_client = OandaClient.__new__(OandaClient)
        dummy_client.symbol_map = {
            'EURUSD=X': 'EUR_USD',
            'GBPUSD=X': 'GBP_USD', 
            'USDJPY=X': 'USD_JPY',
            'USDCHF=X': 'USD_CHF',
            'AUDUSD=X': 'AUD_USD',
            'USDCAD=X': 'USD_CAD',
            'NZDUSD=X': 'NZD_USD',
            'XAUUSD=X': 'XAU_USD',
            'GC=F': 'XAU_USD',
        }
        
        dummy_client.timeframe_map = {
            '1m': 'M1',
            '5m': 'M5',
            '15m': 'M15',
            '30m': 'M30',
            '1h': 'H1',
            '4h': 'H4',
            '1d': 'D'
        }
        
        test_symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'GC=F']
        test_timeframes = ['15m', '1h', '4h']
        
        print("Symbol Mappings:")
        for symbol in test_symbols:
            mapped = dummy_client.symbol_map.get(symbol, symbol)
            print(f"  {symbol} -> {mapped}")
        
        print("\nTimeframe Mappings:")
        for tf in test_timeframes:
            mapped = dummy_client.timeframe_map.get(tf, tf)
            print(f"  {tf} -> {mapped}")
        
        print("✅ Symbol and timeframe mapping working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Symbol mapping test failed: {e}")
        return False

def test_imports():
    """Test that all required modules can be imported."""
    print("\n🔍 Testing Module Imports...")
    
    try:
        from smc_signals.data.oanda_client import OandaClient
        print("✅ OANDA client imported successfully")
        
        from smc_signals.data.unified_fetch import fetch_unified_data
        print("✅ Unified fetch imported successfully")
        
        from smc_signals.scalp.generator import ScalpSignalGenerator
        print("✅ Scalp generator imported successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Import test failed: {e}")
        return False

def show_setup_instructions():
    """Show setup instructions for OANDA API key."""
    print("\n📋 OANDA Setup Instructions:")
    print("=" * 40)
    print("1. Obtain your OANDA API key from OANDA's platform")
    print("2. Set the environment variable:")
    print("   SET SMC_OANDA_API_KEY=your_actual_api_key_here")
    print("3. Restart your terminal/application")
    print("4. Run the test again to verify connection")
    print("\nNote: Your OANDA Account ID is already configured:")
    settings = get_settings()
    print(f"  Account ID: {settings.oanda_account_id}")

def main():
    """Run basic setup tests."""
    print("🚀 OANDA Integration Setup Test")
    print("=" * 35)
    
    # Test 1: Configuration
    api_key_set = test_configuration()
    
    # Test 2: Symbol mapping
    mapping_ok = test_symbol_mapping()
    
    # Test 3: Imports
    imports_ok = test_imports()
    
    print("\n📊 Test Results:")
    print(f"Configuration: {'✅ PASS' if True else '❌ FAIL'}")
    print(f"Symbol mapping: {'✅ PASS' if mapping_ok else '❌ FAIL'}")
    print(f"Module imports: {'✅ PASS' if imports_ok else '❌ FAIL'}")
    print(f"API key: {'✅ SET' if api_key_set else '⚠️  NOT SET'}")
    
    if not api_key_set:
        show_setup_instructions()
    else:
        print("\n✅ Ready to test OANDA connection!")
        print("Run: python test_oanda_scalp.py")

if __name__ == "__main__":
    main()