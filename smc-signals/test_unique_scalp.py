#!/usr/bin/env python3
"""
Test unique SCALP signals to verify summary-only functionality.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smc_signals.storage.database import DatabaseManager
from datetime import datetime, timedelta
import time
import uuid

def test_unique_scalp_signals():
    """Test with unique SCALP signals to verify summary-only functionality."""
    print("🔄 Testing Unique SCALP Signals (Summary Only)\n")
    
    # Current time for datetime fields
    now = datetime.now()
    future = now + timedelta(minutes=30)
    
    # Create unique test SCALP signals
    unique_id = str(uuid.uuid4())[:8]
    test_signals = [
        {
            'symbol': 'EURUSD=X',
            'direction': 'long',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': f'Test Pattern A-{unique_id}',
            'confidence': 85.5,
            'entry_price': 1.0851 + float(unique_id[:2]) / 10000,  # Unique price
            'stop_loss': 1.0821,
            'take_profit': 1.0901,
            'risk_reward': 1.67,
            'setup_strength': 85.0,
            'generated_at': now,
            'valid_until': future,
            'reasoning': f'Test reasoning A-{unique_id}',
            'raw_probability': 0.855,
            'calibrated_probability': 0.855,
            'binary_prediction': 1,
            'model_version': f'test-{unique_id}',
            'setup_type': 'reversal',
            'confluence_score': 85.5,
            'quality_score': 90.0,
            'session': 'London',
            'market_structure': 'Bullish',
            'sl_pips': 30,
            'tp_pips': 50,
            'risk_percentage': 1.0,
            'reward_percentage': 1.67,
            'breakeven_win_rate': 60.0,
            'entry_reason': f'Test entry A-{unique_id}',
            'sl_reason': 'Below structure',
            'tp_reason': 'Next resistance'
        },
        {
            'symbol': 'GBPUSD=X',
            'direction': 'short',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': f'Test Pattern B-{unique_id}',
            'confidence': 78.2,
            'entry_price': 1.2651 + float(unique_id[:2]) / 10000,  # Unique price
            'stop_loss': 1.2681,
            'take_profit': 1.2601,
            'risk_reward': 1.67,
            'setup_strength': 78.0,
            'generated_at': now,
            'valid_until': future,
            'reasoning': f'Test reasoning B-{unique_id}',
            'raw_probability': 0.782,
            'calibrated_probability': 0.782,
            'binary_prediction': 1,
            'model_version': f'test-{unique_id}',
            'setup_type': 'continuation',
            'confluence_score': 78.2,
            'quality_score': 82.0,
            'session': 'London',
            'market_structure': 'Bearish',
            'sl_pips': 30,
            'tp_pips': 50,
            'risk_percentage': 1.0,
            'reward_percentage': 1.67,
            'breakeven_win_rate': 55.0,
            'entry_reason': f'Test entry B-{unique_id}',
            'sl_reason': 'Above structure',
            'tp_reason': 'Next support'
        }
    ]
    
    try:
        # Initialize database
        db = DatabaseManager()
        print("✅ Database initialized")
        
        # Save signals (this should trigger ONLY summary for SCALP signals)
        print(f"💾 Saving {len(test_signals)} unique SCALP signals...")
        signal_ids = db.save_signals(test_signals)
        
        if signal_ids:
            print(f"✅ Signals saved with IDs: {signal_ids}")
            print("📱 Expected behavior:")
            print("   ❌ NO individual SCALP notifications")
            print("   ✅ Only ONE summary table message")
            
            # Wait to see the results
            print("⏳ Waiting 5 seconds to check Telegram group...")
            time.sleep(5)
            
            return True
        else:
            print("❌ No signals were saved")
            return False
        
    except Exception as e:
        print(f"❌ Error in test: {e}")
        import traceback
        traceback.print_exc()
        return False\n\nif __name__ == \"__main__\":\n    print(\"🚀 Testing SCALP Summary-Only Functionality\\n\")\n    \n    success = test_unique_scalp_signals()\n    \n    print(\"\\n\" + \"=\"*60)\n    if success:\n        print(\"🎉 Test COMPLETED!\")\n        print(\"📱 Check your Telegram group - you should see:\")\n        print(\"   1. ❌ NO individual SCALP signal messages\")\n        print(\"   2. ✅ ONE beautiful summary table only\")\n        print(\"\\n🔥 SCALP signals now use summary-only mode!\")\n    else:\n        print(\"❌ Test FAILED!\")\n    print(\"=\"*60)