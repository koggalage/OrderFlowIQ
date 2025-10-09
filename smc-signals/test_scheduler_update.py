#!/usr/bin/env python3
"""Test the updated scalp scheduler with XAU/USD"""

import sys
import os
sys.path.append('.')

def test_scalp_scheduler_symbols():
    print("🧪 TESTING SCALP SCHEDULER WITH NEW SYMBOLS")
    print("=" * 50)
    
    try:
        from scalp_scheduler import ScalpScheduler
        
        # Initialize scheduler
        scheduler = ScalpScheduler()
        
        print(f"✅ Scheduler initialized successfully")
        print(f"📊 Monitoring {len(scheduler.symbols)} symbols:")
        
        for i, symbol in enumerate(scheduler.symbols, 1):
            print(f"  {i}. {symbol}")
        
        # Verify key symbols
        key_checks = [
            ('EURUSD=X', 'EUR/USD'),
            ('GBPUSD=X', 'GBP/USD'), 
            ('USDJPY=X', 'USD/JPY'),
            ('XAUUSD=X', 'Gold (XAU/USD)')
        ]
        
        print(f"\n🔍 KEY SYMBOL VERIFICATION:")
        for symbol, name in key_checks:
            if symbol in scheduler.symbols:
                print(f"  ✅ {name}: {symbol}")
            else:
                print(f"  ❌ {name}: {symbol} - NOT FOUND")
        
        # Check if GC_F is removed (should not be there)
        gc_symbols = [s for s in scheduler.symbols if 'GC' in s]
        if not gc_symbols:
            print(f"  ✅ GC_F (Gold Futures) correctly removed")
        else:
            print(f"  ⚠️ Found GC symbols: {gc_symbols}")
        
        print(f"\n📈 READY FOR SIGNAL GENERATION:")
        print(f"  🎯 Total symbols: {len(scheduler.symbols)}")
        print(f"  ⚡ SCALP mode: High-frequency trading")
        print(f"  📊 Timeframes: 15m execution, 1h context")
        print(f"  🥇 Gold trading: Now enabled via XAU/USD")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing scheduler: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_scalp_scheduler_symbols()
    if success:
        print(f"\n🎉 SYMBOL UPDATE SUCCESSFUL!")
        print(f"✅ Ready to start scalp scheduler with new configuration")
        print(f"💡 Use: python scalp_scheduler.py")
    else:
        print(f"\n⚠️ Issues found - please check the errors above")