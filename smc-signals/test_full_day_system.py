#!/usr/bin/env python3
"""Quick test of DAY trading system with all symbols"""

from smc_signals.day.generator import DaySignalGenerator
from smc_signals.config import Settings

def test_full_day_system():
    """Test DAY trading with all default symbols"""
    print("🚀 Testing DAY Trading System with All Symbols")
    print("=" * 50)
    
    config = Settings()
    generator = DaySignalGenerator(config)
    
    # Generate signals with all default symbols
    signals = generator.generate_signals(min_confidence=0.70)
    
    print(f"\n✅ Generated {len(signals)} DAY signals")
    print("-" * 50)
    
    for i, signal in enumerate(signals, 1):
        print(f"Signal {i}:")
        print(f"  Symbol: {signal['symbol']}")
        print(f"  Direction: {signal['direction']}")
        print(f"  Pattern: {signal['pattern']}")
        print(f"  Confidence: {signal['confidence']:.1f}%")
        print(f"  R:R Ratio: {signal['risk_reward']:.1f}")
        print(f"  Entry: {signal['entry_price']:.5f}")
        print(f"  SL: {signal['stop_loss']:.5f}")
        print(f"  TP: {signal['take_profit']:.5f}")
        
        # Display pip values
        if 'GC' in signal['symbol']:
            print(f"  SL Pips: {signal['sl_pips']:.1f} (Gold)")
            print(f"  TP Pips: {signal['tp_pips']:.1f} (Gold)")
        elif 'BZ' in signal['symbol'] or 'CL' in signal['symbol']:
            print(f"  SL Pips: {signal['sl_pips']:.1f} (Oil)")
            print(f"  TP Pips: {signal['tp_pips']:.1f} (Oil)")
        else:
            print(f"  SL Pips: {signal['sl_pips']:.1f}")
            print(f"  TP Pips: {signal['tp_pips']:.1f}")
        
        print(f"  Confluence: {len(signal['confluence_factors'])} factors")
        print()
    
    # Summary by symbol
    symbols_with_signals = [s['symbol'] for s in signals]
    all_symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X', 'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X', 'GC=F', 'BZ=F']
    
    print("📊 Signal Summary by Symbol:")
    print("-" * 30)
    for symbol in all_symbols:
        count = symbols_with_signals.count(symbol)
        status = "✅" if count > 0 else "⭕"
        print(f"{status} {symbol}: {count} signals")
    
    print(f"\n🎯 Overall Success Rate: {len(signals)}/{len(all_symbols)} symbols with signals")

if __name__ == "__main__":
    test_full_day_system()