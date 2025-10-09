#!/usr/bin/env python3
"""
End-to-end test for SCALP signal generation with summary.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smc_signals.storage.database import DatabaseManager
from smc_signals.notifications.telegram import get_notifier
from datetime import datetime, timedelta
import time

def test_end_to_end_scalp_flow():
    """Test the complete SCALP signal flow with summary."""
    print("🔄 Testing End-to-End SCALP Flow\n")
    
    # Current time for datetime fields
    now = datetime.now()
    future = now + timedelta(minutes=30)
    
    # Create test SCALP signals
    test_signals = [
        {
            'symbol': 'EURUSD=X',
            'direction': 'long',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': 'Bullish Order Block',
            'confidence': 85.5,
            'entry_price': 1.0850,
            'stop_loss': 1.0820,
            'take_profit': 1.0900,
            'risk_reward': 1.67,
            'setup_strength': 85.0,  # Numeric value
            'generated_at': now,
            'valid_until': future,
            'reasoning': 'Strong bullish order block with confluence',
            'raw_probability': 0.855,
            'calibrated_probability': 0.855,
            'binary_prediction': 1,
            'model_version': 'test-v1.0',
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
            'entry_reason': 'Order block test',
            'sl_reason': 'Below structure',
            'tp_reason': 'Next resistance'
        },
        {
            'symbol': 'GBPUSD=X',
            'direction': 'short',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': 'Bearish Imbalance',
            'confidence': 78.2,
            'entry_price': 1.2650,
            'stop_loss': 1.2680,
            'take_profit': 1.2600,
            'risk_reward': 1.67,
            'setup_strength': 78.0,  # Numeric value
            'generated_at': now,
            'valid_until': future,
            'reasoning': 'Bearish imbalance with momentum',
            'raw_probability': 0.782,
            'calibrated_probability': 0.782,
            'binary_prediction': 1,
            'model_version': 'test-v1.0',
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
            'entry_reason': 'Imbalance test',
            'sl_reason': 'Above structure',
            'tp_reason': 'Next support'
        }
    ]
    
    try:
        # Initialize database
        db = DatabaseManager()
        print("✅ Database initialized")
        
        # Get initial count
        initial_signals = db.get_signals(days_back=1)  # Get signals from last day
        initial_count = len(initial_signals)
        print(f"📊 Current signals in DB: {initial_count}")
        
        # Save signals (this should trigger notifications AND summary)
        print(f"💾 Saving {len(test_signals)} test SCALP signals...")
        signal_ids = db.save_signals(test_signals)
        
        if signal_ids:
            print(f"✅ Signals saved with IDs: {signal_ids}")
            print("📤 Individual notifications and summary should be sent!")
            
            # Wait to see the results
            print("⏳ Waiting 5 seconds to check results...")
            time.sleep(5)
            
            # Check final count
            final_signals = db.get_signals(days_back=1)  # Get signals from last day
            final_count = len(final_signals)
            new_signals = final_count - initial_count
            print(f"📈 New signals added: {new_signals}")
            
            return True
        else:
            print("❌ No signals were saved (probably duplicates)")
            return False
        
    except Exception as e:
        print(f"❌ Error in end-to-end test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Starting End-to-End SCALP Flow Test\n")
    
    success = test_end_to_end_scalp_flow()
    
    print("\n" + "="*50)
    if success:
        print("🎉 End-to-End Test PASSED!")
        print("📱 Check your Telegram group for:")
        print("   1. Individual signal notifications")
        print("   2. SCALP summary table")
    else:
        print("❌ End-to-End Test FAILED!")
    print("="*50)