#!/usr/bin/env python3
"""
Test 4H Data Fetching Issue Debug
Identify and fix the 4h interval price reconstruction error.
"""

import sys
import traceback
from pathlib import Path

# Add the project directory to Python path
sys.path.append(str(Path(__file__).parent))

def test_4h_data_fetching():
    """Test 4h data fetching to identify the issue."""
    print("🔍 TESTING 4H DATA FETCHING")
    print("=" * 40)
    
    try:
        print("1. Importing required modules...")
        from smc_signals.data.fetch import load_ohlcv, map_timeframe_to_yfinance
        from smc_signals.config import Settings
        print("   ✅ Imports successful")
        
        print("\n2. Testing timeframe mapping...")
        yf_interval = map_timeframe_to_yfinance('4h')
        print(f"   4h maps to: {yf_interval}")
        
        print("\n3. Testing 4h data loading...")
        print("   Loading EURUSD=X 4h data...")
        
        # Test with minimal lookback first
        data = load_ohlcv('EURUSD=X', '4h', 7)  # 7 days
        print(f"   ✅ Success: Loaded {len(data)} bars of 4h data")
        print(f"   Data range: {data.index[0]} to {data.index[-1]}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        print("\n📋 Full Error Traceback:")
        traceback.print_exc()
        return False

def test_alternative_intervals():
    """Test other intervals to see if the issue is specific to 4h."""
    print("\n🔍 TESTING OTHER INTERVALS")
    print("=" * 35)
    
    intervals_to_test = ['1h', '2h', '1d']
    
    for interval in intervals_to_test:
        try:
            from smc_signals.data.fetch import load_ohlcv
            print(f"Testing {interval}...")
            data = load_ohlcv('EURUSD=X', interval, 7)
            print(f"   ✅ {interval}: {len(data)} bars")
        except Exception as e:
            print(f"   ❌ {interval}: {str(e)}")

def test_yfinance_directly():
    """Test yfinance library directly with 4h interval."""
    print("\n🔍 TESTING YFINANCE DIRECTLY")
    print("=" * 35)
    
    try:
        import yfinance as yf
        from datetime import datetime, timedelta
        
        print("Testing yfinance 4h interval directly...")
        ticker = yf.Ticker('EURUSD=X')
        
        start_date = datetime.now() - timedelta(days=14)
        
        print(f"Fetching data from {start_date}...")
        df = ticker.history(
            start=start_date,
            interval='4h',
            auto_adjust=False,
            prepost=False,
            repair=True
        )
        
        if not df.empty:
            print(f"   ✅ Direct yfinance: {len(df)} bars")
            print(f"   Columns: {list(df.columns)}")
        else:
            print("   ⚠️  Direct yfinance returned empty DataFrame")
            
    except Exception as e:
        print(f"   ❌ Direct yfinance error: {str(e)}")
        traceback.print_exc()

def suggest_fixes():
    """Suggest potential fixes for the 4h interval issue."""
    print("\n💡 POTENTIAL FIXES")
    print("=" * 20)
    
    fixes = [
        "1. Update yfinance library:",
        "   pip install --upgrade yfinance",
        "",
        "2. Check Yahoo Finance API limits:",
        "   4h interval may have specific limitations",
        "",
        "3. Try alternative data sources:",
        "   Consider using different time intervals",
        "",
        "4. Implement 4h reconstruction:",
        "   Build 4h bars from 1h data internally",
        "",
        "5. Cache workaround:",
        "   Use cached 1h data and resample to 4h"
    ]
    
    for fix in fixes:
        print(f"   {fix}")

def implement_4h_reconstruction():
    """Implement 4h interval reconstruction from 1h data."""
    print("\n🔧 IMPLEMENTING 4H RECONSTRUCTION")
    print("=" * 40)
    
    try:
        from smc_signals.data.fetch import load_ohlcv
        from smc_signals.data.ohlcv_schema import resample_ohlcv
        
        print("1. Loading 1h data...")
        data_1h = load_ohlcv('EURUSD=X', '1h', 14)
        print(f"   ✅ Loaded {len(data_1h)} bars of 1h data")
        
        print("2. Resampling to 4h...")
        data_4h = resample_ohlcv(data_1h, '4H')
        print(f"   ✅ Resampled to {len(data_4h)} bars of 4h data")
        
        print("3. Validation...")
        if len(data_4h) > 0:
            print(f"   ✅ 4h data range: {data_4h.index[0]} to {data_4h.index[-1]}")
            print("   ✅ 4h reconstruction successful!")
            return data_4h
        else:
            print("   ❌ 4h reconstruction failed - no data")
            return None
            
    except Exception as e:
        print(f"   ❌ 4h reconstruction error: {str(e)}")
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("🚀 4H INTERVAL DEBUG SESSION")
    print("=" * 35)
    
    # Test 4h data fetching
    success = test_4h_data_fetching()
    
    if not success:
        # Test other intervals
        test_alternative_intervals()
        
        # Test yfinance directly
        test_yfinance_directly()
        
        # Suggest fixes
        suggest_fixes()
        
        # Try reconstruction
        print("\n🔧 ATTEMPTING 4H RECONSTRUCTION...")
        data_4h = implement_4h_reconstruction()
        
        if data_4h is not None:
            print("\n✅ 4H RECONSTRUCTION SUCCESSFUL!")
            print("   This can be used as a workaround for the yfinance 4h issue")
        else:
            print("\n❌ 4H RECONSTRUCTION FAILED")
    else:
        print("\n✅ 4H DATA FETCHING IS WORKING CORRECTLY!")
    
    print("\n" + "=" * 35)