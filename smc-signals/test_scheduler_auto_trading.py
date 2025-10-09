#!/usr/bin/env python3
"""Quick test of scalp scheduler with auto-trading enabled."""

import sys
sys.path.append('.')

from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.trading.auto_trading import AutoTradingManager
from smc_signals.config import get_settings

def test_scalp_scheduler_with_auto_trading():
    """Test one cycle of the scalp scheduler with auto-trading."""
    print("🚀 TESTING SCALP SCHEDULER WITH AUTO-TRADING")
    print("=" * 50)
    
    # Initialize components
    config = get_settings()
    generator = ScalpSignalGenerator(config)
    auto_trader = AutoTradingManager(config)
    
    print(f"📊 Data Source: {config.data_source}")
    print(f"🤖 Auto-Trading: {'✅ ENABLED' if auto_trader.enabled else '⚪ DISABLED'}")
    
    # Test with a few symbols
    test_symbols = ["EURUSD=X", "GBPUSD=X"]
    
    print(f"\n🔍 GENERATING SIGNALS:")
    print("-" * 30)
    
    total_signals = 0
    executed_trades = 0
    
    for symbol in test_symbols:
        print(f"\n📈 Processing {symbol}...")
        
        try:
            signals = generator.generate_signals([symbol])
            
            if signals:
                print(f"  ✅ Generated {len(signals)} signals")
                
                for signal in signals:
                    total_signals += 1
                    pattern = signal.get('pattern', 'Unknown')
                    direction = signal.get('direction', 'Unknown') 
                    confidence = signal.get('confidence', 0)
                    entry = signal.get('entry_price', 0)
                    
                    print(f"    🎯 {pattern} {direction} @ {entry:.5f} ({confidence:.1f}%)")
                    
                    # Add signal ID and type for auto-trading
                    signal['id'] = f"test_{symbol}_{int(entry*10000)}"
                    signal['signal_type'] = 'SCALP'
                    
                    # Test auto-trading execution
                    if auto_trader.should_execute_signal(signal):
                        print(f"    🤖 Would execute auto-trade")
                        executed_trades += 1
                    else:
                        print(f"    ⚪ Would skip auto-trade")
            else:
                print(f"  ⚪ No signals found")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n📊 TEST SUMMARY:")
    print("=" * 50)
    print(f"  Symbols Tested: {len(test_symbols)}")
    print(f"  Signals Generated: {total_signals}")
    print(f"  Would Execute Trades: {executed_trades}")
    print(f"  Execution Rate: {(executed_trades/total_signals*100):.1f}%" if total_signals > 0 else "  No signals to execute")
    
    if auto_trader.enabled and executed_trades > 0:
        print(f"\n✅ READY FOR LIVE TRADING:")
        print(f"  🚀 Run: python scalp_scheduler.py")
        print(f"  📱 Monitor Telegram for trade confirmations")
        print(f"  📊 Trades will be executed automatically on OANDA demo")
    elif not auto_trader.enabled:
        print(f"\n⚪ AUTO-TRADING DISABLED:")
        print(f"  Set SMC_AUTO_TRADING_ENABLED=true to enable")
    else:
        print(f"\n🎯 SYSTEM READY:")
        print(f"  No signals in current market conditions")
        print(f"  Auto-trading will activate when SCALP signals are detected")

if __name__ == "__main__":
    test_scalp_scheduler_with_auto_trading()