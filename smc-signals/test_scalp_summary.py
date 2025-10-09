#!/usr/bin/env python3
"""
Test script for SCALP signal summary functionality.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smc_signals.notifications.telegram import get_notifier
import time

def test_scalp_summary():
    """Test the SCALP signal summary functionality."""
    print("Testing SCALP Signal Summary...")
    
    # Sample SCALP signals
    sample_signals = [
        {
            'id': 1001,
            'symbol': 'EURUSD',
            'direction': 'long',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': 'Bullish Order Block',
            'confidence': 85.5,
            'entry_price': 1.0850,
            'stop_loss': 1.0820,
            'take_profit': 1.0900,
            'risk_reward': 1.67,
            'timestamp': '2024-12-28 14:30:00'
        },
        {
            'id': 1002,
            'symbol': 'GBPUSD',
            'direction': 'short',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': 'Bearish Imbalance',
            'confidence': 78.2,
            'entry_price': 1.2650,
            'stop_loss': 1.2680,
            'take_profit': 1.2600,
            'risk_reward': 1.67,
            'timestamp': '2024-12-28 14:35:00'
        },
        {
            'id': 1003,
            'symbol': 'USDJPY',
            'direction': 'long',
            'signal_type': 'scalp',
            'timeframe': '5m',
            'pattern': 'Bullish SMC Setup',
            'confidence': 92.8,
            'entry_price': 157.50,
            'stop_loss': 157.20,
            'take_profit': 158.00,
            'risk_reward': 1.67,
            'timestamp': '2024-12-28 14:40:00'
        }
    ]
    
    try:
        # Get notifier
        notifier = get_notifier()
        
        if not notifier.enabled:
            print("❌ Telegram notifier is not enabled")
            return False
        
        print(f"✅ Telegram notifier enabled")
        print(f"📊 Testing summary with {len(sample_signals)} sample SCALP signals")
        
        # Send summary
        results = notifier.send_scalp_summary(sample_signals)
        
        if any(results.values()):
            print("✅ SCALP summary sent successfully!")
            print(f"📋 Results: {results}")
            return True
        else:
            print("❌ Failed to send SCALP summary")
            return False
        
    except Exception as e:
        print(f"❌ Error testing SCALP summary: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_individual_signals():
    """Test sending individual signals first."""
    print("\nTesting Individual Signals...")
    
    # Sample individual signal
    sample_signal = {
        'id': 999,
        'symbol': 'EURUSD',
        'direction': 'long',
        'signal_type': 'scalp',
        'timeframe': '5m',
        'pattern': 'Test Pattern',
        'confidence': 88.5,
        'entry_price': 1.0850,
        'stop_loss': 1.0820,
        'take_profit': 1.0900,
        'risk_reward': 1.67,
        'timestamp': '2024-12-28 14:25:00'
    }
    
    try:
        from smc_signals.notifications.telegram import send_signal_notification
        
        print("📤 Sending individual test signal...")
        success = send_signal_notification(sample_signal)
        
        if success:
            print("✅ Individual signal sent successfully!")
            
            # Wait before sending summary
            print("⏳ Waiting 3 seconds before summary...")
            time.sleep(3)
            
            return True
        else:
            print("❌ Failed to send individual signal")
            return False
            
    except Exception as e:
        print(f"❌ Error sending individual signal: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting SCALP Summary Test\n")
    
    # Test individual signal first
    individual_success = test_individual_signals()
    
    # Test summary
    summary_success = test_scalp_summary()
    
    print("\n" + "="*50)
    print("TEST RESULTS:")
    print(f"Individual Signal: {'✅ PASS' if individual_success else '❌ FAIL'}")
    print(f"Summary Table: {'✅ PASS' if summary_success else '❌ FAIL'}")
    print("="*50)
    
    if individual_success and summary_success:
        print("🎉 All tests passed! SCALP summary feature is working!")
    else:
        print("⚠️ Some tests failed. Check the implementation.")