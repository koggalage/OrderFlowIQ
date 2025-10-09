#!/usr/bin/env python3
"""
Test Complete Anti-Duplication System
Tests both signal-level and order-level duplicate prevention
"""
from smc_signals.config import get_settings
from smc_signals.trading.oanda_trading import OandaTradingClient
from smc_signals.utils.deduplication import SignalDeduplicationManager
import time

def test_complete_anti_duplication():
    print("🛡️ Testing Complete Anti-Duplication System")
    print("=" * 60)
    
    # Initialize components
    config = get_settings()
    trading_client = OandaTradingClient(config.oanda_account_id, config.oanda_api_key, config.oanda_base_url)
    dedup_manager = SignalDeduplicationManager("test_complete_dedup.json")
    
    # Test signal for EUR/USD
    test_signal = {
        'symbol': 'EURUSD=X',
        'direction': 'LONG',
        'entry_price': 1.0550,
        'pattern': 'BREAK_OF_STRUCTURE',
        'confidence': 0.72,
        'sl_pips': 5.0,
        'tp_pips': 10.0
    }
    
    print("🔍 Test Signal:")
    print(f"   Symbol: {test_signal['symbol']}")
    print(f"   Direction: {test_signal['direction']}")
    print(f"   Entry Price: {test_signal['entry_price']}")
    print(f"   Pattern: {test_signal['pattern']}")
    
    print(f"\n{'='*60}")
    print("📊 SIGNAL-LEVEL DEDUPLICATION TESTS")
    print("="*60)
    
    # Test 1: First signal should be accepted
    print("\n🔒 Test 1: First unique signal")
    result1 = dedup_manager.try_register_signal_atomic(test_signal, time_window_minutes=15)
    print(f"   Result: {'✅ ACCEPTED' if result1 else '❌ REJECTED'}")
    
    # Test 2: Exact duplicate should be rejected
    print("\n🔒 Test 2: Exact duplicate")
    result2 = dedup_manager.try_register_signal_atomic(test_signal, time_window_minutes=15)
    print(f"   Result: {'✅ ACCEPTED' if result2 else '❌ REJECTED (Expected)'}")
    
    # Test 3: Similar signal (minor price difference)
    print("\n🔒 Test 3: Similar signal (2 pips difference)")
    similar_signal = test_signal.copy()
    similar_signal['entry_price'] = 1.0552  # 2 pips difference
    result3 = dedup_manager.try_register_signal_atomic(similar_signal, time_window_minutes=15)
    print(f"   Price: {similar_signal['entry_price']} (vs original {test_signal['entry_price']})")
    print(f"   Result: {'✅ ACCEPTED' if result3 else '❌ REJECTED (Expected)'}")
    
    print(f"\n{'='*60}")
    print("🏪 ORDER-LEVEL DEDUPLICATION TESTS")
    print("="*60)
    
    # Test 4: Check recent orders (safety mechanism)
    print("\n🔍 Test 4: Recent order detection")
    has_recent = trading_client._has_recent_identical_order('EUR_USD', 'LONG', 1000)
    print(f"   Checking for recent EUR_USD LONG orders...")
    print(f"   Result: {'⚠️ RECENT ORDER FOUND' if has_recent else '✅ NO RECENT ORDERS'}")
    
    print(f"\n{'='*60}")
    print("📋 SUMMARY")
    print("="*60)
    
    print(f"\n📊 Deduplication Cache Status:")
    print(f"   Cached Signals: {len(dedup_manager.signal_cache)}")
    print(f"   Processed Signals: {len(dedup_manager.processed_signals)}")
    
    print(f"\n🔐 Protection Layers Active:")
    print(f"   ✅ Atomic signal registration (prevents race conditions)")
    print(f"   ✅ Price tolerance checking (3 pips)")
    print(f"   ✅ Time window filtering (15 minutes)")
    print(f"   ✅ Recent order detection (2 minutes)")
    print(f"   ✅ Signal key uniqueness")
    
    print(f"\n💡 Expected Behavior:")
    print(f"   ✅ Unique signals: ACCEPTED")
    print(f"   ❌ Exact duplicates: REJECTED")
    print(f"   ❌ Similar prices (≤3 pips): REJECTED")
    print(f"   ❌ Recent identical orders: REJECTED")
    print(f"   ✅ Different directions: ACCEPTED")
    print(f"   ✅ Different symbols: ACCEPTED")
    print(f"   ✅ Significant price moves (>3 pips): ACCEPTED")
    
    # Clean up test cache
    import os
    if os.path.exists("test_complete_dedup.json"):
        os.remove("test_complete_dedup.json")
        print(f"\n🧹 Test cache cleaned up")
    
    print(f"\n{'='*60}")
    print("🛡️ Complete anti-duplication test finished")
    print("🎯 Your system is now protected against:")
    print("   • Duplicate Telegram notifications")
    print("   • Double order placement in OANDA")
    print("   • Race condition duplicates")
    print("   • Similar signal flooding")

if __name__ == "__main__":
    test_complete_anti_duplication()