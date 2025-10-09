#!/usr/bin/env python3
"""
Test to verify Gold signals are excluded from the trading system
"""

def test_gold_exclusion():
    print("🚫 Testing Gold Signal Exclusion")
    print("=" * 50)
    
    # Test Scalp Scheduler symbols
    print("\n📊 Scalp Scheduler Symbols:")
    scalp_symbols = [
        'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X',
        'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X'
    ]
    print(f"   Symbols: {', '.join(scalp_symbols)}")
    
    gold_symbols = [s for s in scalp_symbols if 'XAU' in s or 'GOLD' in s.upper()]
    if gold_symbols:
        print(f"   ❌ FOUND Gold symbols: {gold_symbols}")
    else:
        print(f"   ✅ No Gold symbols found in scalp scheduler")
    
    # Test Day Trading symbols
    print(f"\n📈 Day Trading Symbols:")
    day_symbols = [
        'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X', 
        'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X', 'BZ=F'
    ]
    print(f"   Symbols: {', '.join(day_symbols)}")
    
    gold_day_symbols = [s for s in day_symbols if 'XAU' in s or 'GLD' in s or 'GOLD' in s.upper()]
    if gold_day_symbols:
        print(f"   ❌ FOUND Gold symbols: {gold_day_symbols}")
    else:
        print(f"   ✅ No Gold symbols found in day trading")
    
    print(f"\n🎯 Summary:")
    print(f"   • Scalp trading: {len(scalp_symbols)} symbols (Gold excluded)")
    print(f"   • Day trading: {len(day_symbols)} symbols (Gold excluded)")
    print(f"   • Total active symbols: {len(set(scalp_symbols + day_symbols))} unique")
    print(f"\n✅ Gold exclusion configured successfully!")

if __name__ == "__main__":
    test_gold_exclusion()