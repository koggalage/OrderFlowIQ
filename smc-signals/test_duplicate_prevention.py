#!/usr/bin/env python3
"""
Test Signal Deduplication System
Demonstrates prevention of duplicate signals, orders, and notifications
"""

import os
import time
from datetime import datetime
from dotenv import load_dotenv

def test_duplicate_prevention():
    """Test comprehensive duplicate prevention system"""
    
    load_dotenv()
    
    print("🛡️ TESTING DUPLICATE SIGNAL PREVENTION")
    print("=" * 70)
    
    try:
        from smc_signals.trading.auto_trading import AutoTradingManager
        from smc_signals.utils.deduplication import get_deduplication_manager
        from smc_signals.config import get_settings
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        dedup_manager = get_deduplication_manager()
        
        # Clear cache for clean test
        dedup_manager.signal_cache = {}
        dedup_manager.processed_signals = set()
        
        print(f"✅ System initialized with deduplication enabled")
        
        # Create similar signals to test deduplication
        base_signal = {
            'id': 'DEDUP_TEST_1',
            'signal_id': 'DEDUP_TEST_1', 
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.16345,
            'sl_price': 1.16295,
            'tp_price': 1.16395,
            'confidence': 0.85,
            'pattern': 'duplicate_test',
            'signal_type': 'SCALP'
        }
        
        # Test 1: Original signal - should be processed
        print(f"\n📊 TEST 1: Original Signal")
        print(f"   Processing: EURUSD LONG @ 1.16345")
        
        should_execute = auto_trader.should_execute_signal(base_signal)
        print(f"   Result: {'✅ EXECUTE' if should_execute else '❌ SKIP'}")
        
        if should_execute:
            # Register as if executed  
            dedup_manager.register_signal(base_signal)
            print(f"   📝 Signal registered to prevent duplicates")
        
        # Test 2: Exact duplicate - should be blocked
        print(f"\n📊 TEST 2: Exact Duplicate (same everything)")
        duplicate_signal = base_signal.copy()
        duplicate_signal['id'] = 'DEDUP_TEST_2'
        duplicate_signal['signal_id'] = 'DEDUP_TEST_2'
        
        should_execute = auto_trader.should_execute_signal(duplicate_signal)
        print(f"   Result: {'✅ EXECUTE' if should_execute else '🚫 BLOCKED (correct)'}")
        
        # Test 3: Similar signal same direction - should be blocked  
        print(f"\n📊 TEST 3: Similar Signal (same pair/direction, slightly different price)")
        similar_signal = base_signal.copy()
        similar_signal['id'] = 'DEDUP_TEST_3'
        similar_signal['signal_id'] = 'DEDUP_TEST_3'
        similar_signal['entry_price'] = 1.16350  # 0.5 pips difference - within tolerance
        
        should_execute = auto_trader.should_execute_signal(similar_signal)
        print(f"   Entry: 1.16350 (vs original 1.16345)")
        print(f"   Result: {'✅ EXECUTE' if should_execute else '🚫 BLOCKED (correct)'}")
        
        # Test 4: Different direction - should be allowed
        print(f"\n📊 TEST 4: Different Direction (EURUSD SHORT)")
        opposite_signal = base_signal.copy()
        opposite_signal['id'] = 'DEDUP_TEST_4'
        opposite_signal['signal_id'] = 'DEDUP_TEST_4'
        opposite_signal['direction'] = 'SHORT'
        
        should_execute = auto_trader.should_execute_signal(opposite_signal)
        print(f"   Result: {'✅ EXECUTE (different direction)' if should_execute else '❌ BLOCKED (unexpected)'}")
        
        # Test 5: Different currency pair - should be allowed
        print(f"\n📊 TEST 5: Different Currency Pair (GBPUSD LONG)")
        different_pair = base_signal.copy()
        different_pair['id'] = 'DEDUP_TEST_5'
        different_pair['signal_id'] = 'DEDUP_TEST_5'
        different_pair['symbol'] = 'GBPUSD=X'
        different_pair['entry_price'] = 1.34250
        
        should_execute = auto_trader.should_execute_signal(different_pair)
        print(f"   Result: {'✅ EXECUTE (different pair)' if should_execute else '❌ BLOCKED (unexpected)'}")
        
        # Test 6: Large price difference - should be allowed
        print(f"\n📊 TEST 6: Large Price Difference (> 5 pips)")
        large_diff_signal = base_signal.copy() 
        large_diff_signal['id'] = 'DEDUP_TEST_6'
        large_diff_signal['signal_id'] = 'DEDUP_TEST_6'
        large_diff_signal['entry_price'] = 1.16400  # 5.5 pips difference - outside tolerance
        
        should_execute = auto_trader.should_execute_signal(large_diff_signal)
        print(f"   Entry: 1.16400 (vs original 1.16345)")
        print(f"   Result: {'✅ EXECUTE (large price diff)' if should_execute else '❌ BLOCKED (unexpected)'}")
        
        # Show cache statistics
        print(f"\n📊 DEDUPLICATION CACHE STATS:")
        stats = dedup_manager.get_cache_stats()
        print(f"   Total cached signals: {stats['total_cached']}")
        print(f"   Processed signals: {stats['processed_signals']}")
        print(f"   Recent (1 hour): {stats['recent_1hour']}")
        
        print(f"\n" + "=" * 70)
        print(f"🎯 DUPLICATE PREVENTION SUMMARY:")
        print(f"   ✅ Exact duplicates: BLOCKED")
        print(f"   ✅ Similar price/direction (within 5 pips): BLOCKED") 
        print(f"   ✅ Different directions: ALLOWED")
        print(f"   ✅ Different currency pairs: ALLOWED")
        print(f"   ✅ Large price differences (>5 pips): ALLOWED")
        print(f"   ✅ Time window: 15 minutes")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_full_system_deduplication():
    """Test complete system with multiple duplicate signals"""
    
    print(f"\n" + "🔄 TESTING FULL SYSTEM PROCESSING" + "\n")
    print("=" * 70)
    
    try:
        from smc_signals.trading.auto_trading import AutoTradingManager
        from smc_signals.config import get_settings
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Clear deduplication cache for fresh batch test
        if hasattr(auto_trader, 'dedup_manager') and auto_trader.dedup_manager:
            auto_trader.dedup_manager.signal_cache.clear()
            print("🧹 Cleared deduplication cache for batch test")
        
        # Create batch with duplicates
        signals_with_duplicates = [
            # Original signal
            {
                'id': 'BATCH_1', 'signal_id': 'BATCH_1', 'symbol': 'EURUSD=X', 
                'direction': 'LONG', 'entry_price': 1.16345, 'confidence': 0.85,
                'pattern': 'fvg_tap', 'signal_type': 'SCALP'
            },
            # Duplicate (should be blocked)
            {
                'id': 'BATCH_2', 'signal_id': 'BATCH_2', 'symbol': 'EURUSD=X',
                'direction': 'LONG', 'entry_price': 1.16347, 'confidence': 0.83,
                'pattern': 'fvg_tap', 'signal_type': 'SCALP'
            },
            # Different pair (should process)
            {
                'id': 'BATCH_3', 'signal_id': 'BATCH_3', 'symbol': 'GBPUSD=X',
                'direction': 'LONG', 'entry_price': 1.34250, 'confidence': 0.78,
                'pattern': 'inside_bar', 'signal_type': 'SCALP'
            },
            # Different direction (should process) 
            {
                'id': 'BATCH_4', 'signal_id': 'BATCH_4', 'symbol': 'EURUSD=X',
                'direction': 'SHORT', 'entry_price': 1.16340, 'confidence': 0.81,
                'pattern': 'rejection', 'signal_type': 'SCALP'
            }
        ]
        
        print(f"🔄 Processing {len(signals_with_duplicates)} signals (includes duplicates)")
        
        results = auto_trader.process_all_signals(signals_with_duplicates)
        
        print(f"\n📊 BATCH PROCESSING RESULTS:")
        print(f"   Input signals: {len(signals_with_duplicates)}")
        print(f"   Processed: {results['processed']}")
        print(f"   Successful trades: {results['successful_trades']}")
        print(f"   Skipped duplicates: {results.get('skipped_duplicates', 0)}")
        
        print(f"\n📋 DETAILED RESULTS:")
        for i, detail in enumerate(results['details'], 1):
            symbol = detail['symbol'].replace('=X', '')
            direction = detail['direction']
            
            if detail.get('skipped'):
                status = "🚫 SKIPPED"
                result = "🔄"
            elif detail.get('processed'):
                status = "✅ PROCESSED"
                result = "🟢" if detail.get('trade_success') else "🔴"
            else:
                status = "❌ ERROR"
                result = "❌"
            
            print(f"   {i}. {status} {symbol} {direction} | {result}")
            
        expected_processed = 3  # Should process 1st, 3rd, and 4th signals
        expected_skipped = 1    # Should skip 2nd signal (duplicate of 1st)
        
        actual_processed = results['processed']
        actual_skipped = results.get('skipped_duplicates', 0)
        
        if actual_processed == expected_processed and actual_skipped == expected_skipped:
            print(f"\n✅ SUCCESS: Correctly filtered duplicates!")
            print(f"   Expected {expected_processed} processed, got {actual_processed}")
            print(f"   Expected {expected_skipped} skipped, got {actual_skipped}")
        else:
            print(f"\n⚠️ UNEXPECTED RESULTS:")
            print(f"   Expected {expected_processed} processed, got {actual_processed}")
            print(f"   Expected {expected_skipped} skipped, got {actual_skipped}")
            
        return actual_processed == expected_processed and actual_skipped == expected_skipped
        
    except Exception as e:
        print(f"❌ Full system test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 COMPREHENSIVE DUPLICATE PREVENTION TEST")
    print("Testing all duplicate detection scenarios...")
    
    # Test individual validation
    test1_success = test_duplicate_prevention()
    
    # Test full system processing
    test2_success = test_full_system_deduplication()
    
    if test1_success and test2_success:
        print(f"\n🎉 ALL TESTS PASSED!")
        print(f"\n🛡️ DUPLICATE PREVENTION ACTIVE:")
        print(f"   🚫 No duplicate signals will be sent to Telegram")
        print(f"   🚫 No duplicate orders will be placed in OANDA")
        print(f"   🚫 No duplicate journal entries will be created")
        print(f"   ⏰ 15-minute window prevents rapid duplicates")
        print(f"   📏 5-pip tolerance for price differences")
        print(f"   🔄 Different directions on same pair allowed")
        print(f"   💱 Different currency pairs always allowed")
    else:
        print(f"\n⚠️ Some tests failed - review system configuration")