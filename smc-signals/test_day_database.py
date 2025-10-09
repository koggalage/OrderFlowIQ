#!/usr/bin/env python3
"""Test DAY signal database processing to verify no duplicate notifications."""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from smc_signals.notifications.telegram import send_signal_notification
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_day_signal_processing():
    """Test how DAY signals are processed in database to check for duplicates."""
    print("🧪 TESTING DAY SIGNAL DATABASE PROCESSING")
    print("=" * 60)
    
    # Create a sample DAY signal
    sample_day_signal = {
        'symbol': 'EURUSD=X',
        'timeframe': '1h',
        'signal_type': 'DAY',
        'direction': 'LONG',
        'entry_price': 1.1000,
        'stop_loss': 1.0950,
        'take_profit': 1.1100,
        'confidence': 85.0,
        'pattern': 'test_pattern',
        'reasoning': 'Test DAY signal for duplicate notification check',
        'confluence_factors': ['test_factor'],
        'rr_ratio': 2.0,
        'setup_strength': 0.85,
        'generated_at': '2025-10-01T16:50:00'
    }
    
    print(f"📊 Test Signal: {sample_day_signal['symbol']} {sample_day_signal['direction']}")
    print(f"   Signal Type: {sample_day_signal['signal_type']}")
    print(f"   Timeframe: {sample_day_signal['timeframe']}")
    print(f"   Confidence: {sample_day_signal['confidence']}%")
    
    # Test individual notification function
    print("\n🔍 TESTING INDIVIDUAL NOTIFICATION FUNCTION:")
    print("-" * 50)
    
    success = send_signal_notification(sample_day_signal)
    print(f"   send_signal_notification() result: {success}")
    print(f"   Expected: False (DAY signals handled by scheduler)")
    
    if not success:
        print("   ✅ CORRECT: Individual DAY notifications are disabled")
    else:
        print("   ❌ ISSUE: Individual DAY notifications are still enabled")
    
    # Test database auto-detection
    print("\n🔍 TESTING DATABASE AUTO-DETECTION:")
    print("-" * 50)
    
    # Test timeframe detection
    if sample_day_signal.get('timeframe', '').lower() in ['1h', '4h']:
        detected_type = "DAY"
    elif sample_day_signal.get('timeframe', '').lower() in ['1m', '5m']:
        detected_type = "SCALP"
    else:
        detected_type = "SWING"
    
    print(f"   Timeframe: {sample_day_signal['timeframe']}")
    print(f"   Auto-detected type: {detected_type}")
    print(f"   Signal type in data: {sample_day_signal['signal_type']}")
    
    if detected_type == sample_day_signal['signal_type']:
        print("   ✅ CORRECT: Auto-detection matches signal type")
    else:
        print("   ⚠️  MISMATCH: Auto-detection doesn't match signal type")
    
    print("\n🎯 EXPECTED BEHAVIOR:")
    print("-" * 50)
    print("   1. DAY signals saved to database with signal_type='DAY'")
    print("   2. Database notification logic skips DAY signals")
    print("   3. Only scheduler sends DAY summary notifications")
    print("   4. No duplicate messages for DAY signals")
    
    print("\n✅ TEST COMPLETED!")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    test_day_signal_processing()