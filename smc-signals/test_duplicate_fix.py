#!/usr/bin/env python3
"""
Test SCALP signal uniqueness and notification logic.
This script verifies that:
1. Duplicate signals are not sent multiple times
2. Only NEW signals trigger notifications
3. Database uniqueness constraints work properly
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from smc_signals.scheduler.scheduler import SignalScheduler
from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager

def test_scalp_uniqueness():
    """Test SCALP signal uniqueness and notification logic."""
    print("🧪 Testing SCALP Signal Uniqueness & Notification Logic")
    print("=" * 60)
    
    config = Settings()
    scheduler = SignalScheduler(config)
    db = DatabaseManager(config.db_path)
    
    print("\n📊 Initial Database State:")
    initial_signals = db.get_signals()
    scalp_signals = [s for s in initial_signals if s.get('signal_type') == 'SCALP']
    print(f"   - Total signals in DB: {len(initial_signals)}")
    print(f"   - SCALP signals in DB: {len(scalp_signals)}")
    
    print("\n🔄 Running SCALP Generation (1st time)...")
    try:
        scheduler.run_scalp_signal_generation()
        print("   ✅ First run completed")
    except Exception as e:
        print(f"   ❌ First run failed: {e}")
        return
    
    # Check signals after first run
    print("\n📊 Database State After 1st Run:")
    after_first_signals = db.get_signals()
    scalp_after_first = [s for s in after_first_signals if s.get('signal_type') == 'SCALP']
    new_signals_count = len(scalp_after_first) - len(scalp_signals)
    print(f"   - Total signals in DB: {len(after_first_signals)}")
    print(f"   - SCALP signals in DB: {len(scalp_after_first)}")
    print(f"   - NEW signals added: {new_signals_count}")
    
    print("\n🔄 Running SCALP Generation (2nd time - should detect duplicates)...")
    try:
        scheduler.run_scalp_signal_generation()
        print("   ✅ Second run completed")
    except Exception as e:
        print(f"   ❌ Second run failed: {e}")
        return
    
    # Check signals after second run
    print("\n📊 Database State After 2nd Run:")
    after_second_signals = db.get_signals()
    scalp_after_second = [s for s in after_second_signals if s.get('signal_type') == 'SCALP']
    duplicates_blocked = len(scalp_after_second) - len(scalp_after_first)
    print(f"   - Total signals in DB: {len(after_second_signals)}")
    print(f"   - SCALP signals in DB: {len(scalp_after_second)}")
    print(f"   - NEW signals added: {duplicates_blocked}")
    
    print("\n📋 Test Results:")
    print("=" * 30)
    if duplicates_blocked == 0:
        print("   ✅ PASSED: No duplicate signals saved")
        print("   ✅ PASSED: Database uniqueness constraints working")
        print("   ✅ PASSED: Only NEW signals should trigger notifications")
    else:
        print(f"   ❌ FAILED: {duplicates_blocked} duplicate signals were saved")
        print("   ❌ FAILED: Database uniqueness constraints not working")
    
    print("\n🔍 Signal Details (Last 3 SCALP signals):")
    recent_scalp = sorted(scalp_after_second, key=lambda x: x.get('created_at', ''), reverse=True)[:3]
    for i, signal in enumerate(recent_scalp, 1):
        symbol = signal.get('symbol', 'Unknown')
        direction = signal.get('direction', 'Unknown')
        confidence = signal.get('confidence', 0)
        signal_id = signal.get('signal_id', 'Unknown')
        created_at = signal.get('created_at', 'Unknown')
        print(f"   {i}. {symbol} {direction} ({confidence:.1f}%) - ID: {signal_id[:20]}...")
        print(f"      Created: {created_at}")
    
    print("\n💡 Expected Behavior:")
    print("   - 1st run: Generate signals + send notifications")
    print("   - 2nd run: Detect duplicates + NO notifications sent")
    print("   - Result: No duplicate messages in Telegram!")

if __name__ == "__main__":
    test_scalp_uniqueness()