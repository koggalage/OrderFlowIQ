#!/usr/bin/env python3
"""
Test Atomic Deduplication System
Verify that duplicate signals are properly blocked
"""
import time
from datetime import datetime
from smc_signals.utils.deduplication import SignalDeduplicationManager

def test_atomic_deduplication():
    print("🔒 Testing Atomic Deduplication System")
    print("=" * 50)
    
    # Initialize deduplication manager
    dedup = SignalDeduplicationManager("test_signal_cache.json")
    
    # Test signal
    base_signal = {
        'symbol': 'EURUSD=X',
        'direction': 'LONG',
        'entry_price': 1.0500,
        'pattern': 'BREAK_OF_STRUCTURE',
        'confidence': 0.75
    }
    
    print("📊 Test 1: First signal should be accepted")
    result1 = dedup.try_register_signal_atomic(base_signal, time_window_minutes=15)
    print(f"   Result: {'✅ ACCEPTED' if result1 else '❌ REJECTED'}")
    
    print("\n📊 Test 2: Exact duplicate should be rejected")
    result2 = dedup.try_register_signal_atomic(base_signal, time_window_minutes=15)
    print(f"   Result: {'✅ ACCEPTED' if result2 else '❌ REJECTED (Expected)'}")
    
    print("\n📊 Test 3: Similar price (within 3 pips) should be rejected")
    similar_signal = base_signal.copy()
    similar_signal['entry_price'] = 1.0502  # 2 pips difference
    result3 = dedup.try_register_signal_atomic(similar_signal, time_window_minutes=15)
    print(f"   Price: {similar_signal['entry_price']} (2 pips from original)")
    print(f"   Result: {'✅ ACCEPTED' if result3 else '❌ REJECTED (Expected)'}")
    
    print("\n📊 Test 4: Different direction should be accepted")
    opposite_signal = base_signal.copy()
    opposite_signal['direction'] = 'SHORT'
    result4 = dedup.try_register_signal_atomic(opposite_signal, time_window_minutes=15)
    print(f"   Direction: {opposite_signal['direction']}")
    print(f"   Result: {'✅ ACCEPTED (Expected)' if result4 else '❌ REJECTED'}")
    
    print("\n📊 Test 5: Significant price difference should be accepted")
    different_price_signal = base_signal.copy()
    different_price_signal['entry_price'] = 1.0520  # 20 pips difference
    different_price_signal['direction'] = 'LONG'  # Same direction
    result5 = dedup.try_register_signal_atomic(different_price_signal, time_window_minutes=15)
    print(f"   Price: {different_price_signal['entry_price']} (20 pips from original)")
    print(f"   Result: {'✅ ACCEPTED (Expected)' if result5 else '❌ REJECTED'}")
    
    print("\n📊 Test 6: Different symbol should be accepted")
    different_symbol_signal = base_signal.copy()
    different_symbol_signal['symbol'] = 'GBPUSD=X'
    result6 = dedup.try_register_signal_atomic(different_symbol_signal, time_window_minutes=15)
    print(f"   Symbol: {different_symbol_signal['symbol']}")
    print(f"   Result: {'✅ ACCEPTED (Expected)' if result6 else '❌ REJECTED'}")
    
    print("\n📊 Cache Status:")
    print(f"   Cached Signals: {len(dedup.signal_cache)}")
    print(f"   Processed Signals: {len(dedup.processed_signals)}")
    
    # Show cache contents
    print("\n📋 Cache Contents:")
    for i, (key, data) in enumerate(dedup.signal_cache.items(), 1):
        symbol = data.get('symbol', '').replace('=X', '')
        direction = data.get('direction', '')
        price = data.get('entry_price', 0)
        timestamp = data.get('timestamp', '')[:19]  # Remove microseconds
        print(f"   {i}. {symbol} {direction} @ {price} - {timestamp}")
    
    print(f"\n{'='*50}")
    print("🔒 Atomic deduplication test completed")
    
    # Clean up test cache
    import os
    if os.path.exists("test_signal_cache.json"):
        os.remove("test_signal_cache.json")
        print("🧹 Test cache cleaned up")

if __name__ == "__main__":
    test_atomic_deduplication()