#!/usr/bin/env python3
"""
Test Enhanced Duplicate Prevention System
Tests the new multi-layer duplicate prevention mechanisms.
"""

import sys
import os
from datetime import datetime
import time

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from smc_signals.config import get_settings
from smc_signals.trading.auto_trading import AutoTradingManager

def test_enhanced_duplicate_prevention():
    """Test the enhanced duplicate prevention system."""
    print("🧪 Testing Enhanced Duplicate Prevention System")
    print("=" * 60)
    
    try:
        # Initialize config and auto trader
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        if not auto_trader.enabled:
            print("⚠️ Auto-trading is disabled - enabling for test")
            auto_trader.enabled = True
        
        # Test signal - same signal processed multiple times
        test_signal = {
            'id': 'test_dup_001',
            'signal_id': 'test_dup_001',
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.16123,
            'stop_loss': 1.15873,
            'take_profit': 1.16623,
            'confidence': 0.75,
            'signal_type': 'SCALP',
            'timeframe': '15m',
            'pattern': 'test_duplicate_prevention',
            'created_at': datetime.now().isoformat()
        }
        
        print(f"📊 Test Signal: {test_signal['symbol']} {test_signal['direction']} @ {test_signal['entry_price']}")
        print(f"🎯 Signal ID: {test_signal['id']}")
        print()
        
        # Test 1: First execution attempt
        print("🔄 Test 1: First execution attempt")
        result1 = auto_trader.execute_signal(test_signal.copy())
        
        if result1:
            if result1.get('success'):
                print(f"✅ First attempt: SUCCESS - Trade ID: {result1.get('trade_id')}")
            elif result1.get('skipped'):
                print(f"🚫 First attempt: SKIPPED - {result1.get('error')}")
            else:
                print(f"❌ First attempt: FAILED - {result1.get('error')}")
        else:
            print("❌ First attempt: No result returned")
        
        print()
        
        # Test 2: Immediate duplicate attempt (should be blocked)
        print("🔄 Test 2: Immediate duplicate attempt (should be blocked)")
        result2 = auto_trader.execute_signal(test_signal.copy())
        
        if result2:
            if result2.get('success'):
                print(f"⚠️ Second attempt: SUCCESS - This should NOT happen! Trade ID: {result2.get('trade_id')}")
            elif result2.get('skipped'):
                print(f"✅ Second attempt: CORRECTLY BLOCKED - {result2.get('error')}")
            else:
                print(f"❌ Second attempt: FAILED - {result2.get('error')}")
        else:
            print("❌ Second attempt: No result returned")
        
        print()
        
        # Test 3: Wait 2 seconds and try again (should still be blocked)
        print("🔄 Test 3: After 2 seconds delay (should still be blocked)")
        time.sleep(2)
        result3 = auto_trader.execute_signal(test_signal.copy())
        
        if result3:
            if result3.get('success'):
                print(f"⚠️ Third attempt: SUCCESS - This should NOT happen! Trade ID: {result3.get('trade_id')}")
            elif result3.get('skipped'):
                print(f"✅ Third attempt: CORRECTLY BLOCKED - {result3.get('error')}")
            else:
                print(f"❌ Third attempt: FAILED - {result3.get('error')}")
        else:
            print("❌ Third attempt: No result returned")
        
        print()
        
        # Test 4: Process multiple signals in batch (should detect duplicates)
        print("🔄 Test 4: Batch processing with duplicates")
        
        duplicate_signals = [
            test_signal.copy(),
            test_signal.copy(),  # Exact duplicate
            {**test_signal.copy(), 'id': 'test_dup_002', 'entry_price': 1.16125},  # Slightly different price
            test_signal.copy()   # Another exact duplicate
        ]
        
        batch_results = auto_trader.process_all_signals(duplicate_signals)
        
        print(f"📊 Batch Results:")
        print(f"   Total signals: {batch_results['total_signals']}")
        print(f"   Processed: {batch_results['processed']}")
        print(f"   Successful trades: {batch_results['successful_trades']}")
        print(f"   Failed trades: {batch_results['failed_trades']}")
        print(f"   Blocked duplicates: {batch_results['skipped_duplicates']}")
        
        print()
        print("🎯 Expected Results:")
        print("   - First signal should be processed (success or fail)")
        print("   - 2nd and 4th signals should be blocked as duplicates")
        print("   - 3rd signal might be processed (different price)")
        print("   - Blocked duplicates should be >= 2")
        
        if batch_results['skipped_duplicates'] >= 2:
            print("✅ Duplicate prevention working correctly!")
            return True
        else:
            print("❌ Duplicate prevention needs improvement")
            return False
        
    except Exception as e:
        print(f"❌ Error in duplicate prevention test: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Enhanced Duplicate Prevention Test")
    print("=" * 60)
    
    success = test_enhanced_duplicate_prevention()
    
    if success:
        print("\n✅ Enhanced duplicate prevention system is working!")
    else:
        print("\n❌ Enhanced duplicate prevention system needs attention")
    
    print("\n🔒 Multi-Layer Protection:")
    print("   1. Signal fingerprint cache (prevents same signal processing)")
    print("   2. OANDA transaction history check (prevents identical orders)")
    print("   3. In-memory order cache (fast duplicate detection)")
    print("   4. Removed fallback processing (prevents double execution)")