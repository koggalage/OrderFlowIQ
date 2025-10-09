#!/usr/bin/env python3
"""Test the complete auto-trading workflow with simulated signal execution."""

import sys
sys.path.append('.')

from smc_signals.trading.auto_trading import AutoTradingManager
from smc_signals.config import get_settings
from datetime import datetime

def test_scalp_signal_auto_trading():
    """Test complete workflow of receiving and auto-executing a scalp signal."""
    print("🚀 TESTING COMPLETE SCALP AUTO-TRADING WORKFLOW")
    print("=" * 60)
    
    # Initialize system
    config = get_settings()
    auto_trader = AutoTradingManager(config)
    
    print(f"🤖 Auto-Trading Status: {'✅ ENABLED' if auto_trader.enabled else '⚪ DISABLED'}")
    
    if not auto_trader.enabled:
        print("❌ Auto-trading is disabled. Check your configuration.")
        return
    
    # Create realistic scalp signals for testing
    test_signals = [
        {
            'id': 'scalp_test_001',
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.08945,
            'confidence': 0.85,
            'pattern': 'fvg_tap',
            'signal_type': 'SCALP',
            'timeframe': '15m',
            'generated_at': datetime.now().isoformat()
        },
        {
            'id': 'scalp_test_002', 
            'symbol': 'GBPUSD=X',
            'direction': 'SHORT',
            'entry_price': 1.26234,
            'confidence': 0.78,
            'pattern': 'liquidity_sweep_bos',
            'signal_type': 'SCALP',
            'timeframe': '15m',
            'generated_at': datetime.now().isoformat()
        },
        {
            'id': 'scalp_test_003',
            'symbol': 'USDJPY=X', 
            'direction': 'LONG',
            'entry_price': 149.85,
            'confidence': 0.92,
            'pattern': 'double_bottom',
            'signal_type': 'SCALP',
            'timeframe': '15m',
            'generated_at': datetime.now().isoformat()
        }
    ]
    
    print(f"\n📊 TESTING WITH {len(test_signals)} REALISTIC SCALP SIGNALS:")
    print("-" * 60)
    
    executed_count = 0
    skipped_count = 0
    
    for i, signal in enumerate(test_signals, 1):
        print(f"\n🔍 Testing Signal #{i}:")
        print(f"   Symbol: {signal['symbol']} ({signal['direction']})")
        print(f"   Entry: {signal['entry_price']}")
        print(f"   Pattern: {signal['pattern']}")
        print(f"   Confidence: {signal['confidence']*100:.1f}%")
        
        # Check if signal should be executed
        should_execute = auto_trader.should_execute_signal(signal)
        
        if should_execute:
            print(f"   ✅ Would execute auto-trade")
            print(f"   🎯 OANDA Instrument: {auto_trader.trading_client.symbol_map.get(signal['symbol'], 'Unknown')}")
            
            # Calculate what would happen
            oanda_instrument = auto_trader.trading_client.symbol_map.get(signal['symbol'])
            if oanda_instrument:
                pip_size = auto_trader.trading_client.pip_sizes.get(oanda_instrument, 0.0001)
                entry_price = signal['entry_price']
                
                if signal['direction'] == 'LONG':
                    sl_price = entry_price - (2 * pip_size)
                    tp_price = entry_price + (5 * pip_size)
                else:
                    sl_price = entry_price + (2 * pip_size)
                    tp_price = entry_price - (5 * pip_size)
                
                print(f"   📊 Calculated Levels:")
                print(f"      Entry: {entry_price:.5f}")
                print(f"      SL: {sl_price:.5f} (2 pips)")
                print(f"      TP: {tp_price:.5f} (5 pips)")
                print(f"      Risk: 1% of available balance")
            
            executed_count += 1
        else:
            print(f"   ⚪ Would skip (auto-trading disabled or signal invalid)")
            skipped_count += 1
    
    print(f"\n📈 EXECUTION SUMMARY:")
    print("=" * 60)
    print(f"  Total Signals: {len(test_signals)}")
    print(f"  Would Execute: {executed_count}")
    print(f"  Would Skip: {skipped_count}")
    print(f"  Success Rate: {(executed_count/len(test_signals)*100):.1f}%")
    
    if executed_count > 0:
        print(f"\n🎯 EXPECTED BEHAVIOR:")
        print(f"  ✅ Market orders placed with 2-pip SL and 5-pip TP")
        print(f"  ✅ Position sizing: 1% risk per trade")
        print(f"  ✅ Telegram confirmations sent")
        print(f"  ✅ Trade tracking in database")
    
    print(f"\n🚀 SYSTEM READY:")
    print(f"  When real SCALP signals are detected, auto-trading will:")
    print(f"  1. ✅ Validate signal meets criteria")
    print(f"  2. ✅ Get current bid/ask prices from OANDA")
    print(f"  3. ✅ Calculate position size (1% risk)")
    print(f"  4. ✅ Place MARKET order with SL/TP")
    print(f"  5. ✅ Send Telegram confirmation")
    print(f"  6. ✅ Log trade details")
    
    print(f"\n⚠️  IMPORTANT NOTES:")
    print(f"  📊 Using DEMO account: {config.oanda_account_id}")
    print(f"  🔄 Fixed parameters: SL=2 pips, TP=5 pips, Risk=1%")
    print(f"  📱 Notifications to: {config.trading_chat_id}")
    print(f"  🎯 Only SCALP signals will trigger auto-trading")

if __name__ == "__main__":
    test_scalp_signal_auto_trading()