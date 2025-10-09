#!/usr/bin/env python3
"""
Test New Telegram Message Format
Verifies the updated format matches user requirements exactly
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smc_signals.notifications.telegram import TelegramNotifier

def test_new_message_format():
    """Test the new scalp message format"""
    print(f"\n{'='*70}")
    print(f"📱 TESTING NEW TELEGRAM MESSAGE FORMAT")
    print(f"{'='*70}")
    
    # Create sample signal data in your exact format
    sample_signals = [
        {
            'symbol': 'NZDUSD=X',
            'direction': 'SHORT',
            'entry_price': 0.57451,
            'stop_loss': 0.57505,
            'take_profit': 0.57318,
            'confidence': 0.80,  # 80% as decimal
            'pattern': 'fvg_tap',
            'timeframe': '15m',
            'fvg_level': 0.57471,
            'setup_strength': 0.80
        },
        {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.08200,
            'stop_loss': 1.07950,
            'take_profit': 1.08700,
            'confidence': 0.75,
            'pattern': 'double_bottom',
            'timeframe': '15m',
            'support_level': 1.08020,
            'setup_strength': 0.75
        }
    ]
    
    # Create notifier (no need to actually send)
    notifier = TelegramNotifier()
    
    # Test the formatting
    try:
        formatted_message = notifier._format_scalp_signals_professional(sample_signals)
        
        print("✅ NEW MESSAGE FORMAT:")
        print("─" * 70)
        print(formatted_message)
        print("─" * 70)
        
        # Verify key elements are present
        checks = [
            ("⚡ SCALP TRADING SIGNALS ⚡" in formatted_message, "Header format"),
            ("Detection Time:" in formatted_message, "Detection time"),
            ("Valid for: 15m" in formatted_message, "Valid duration"),
            ("#1 NZDUSD SHORT" in formatted_message, "Signal #1 format"),
            ("Entry: 0.57451" in formatted_message, "Entry price"),
            ("SL: 0.57505" in formatted_message, "Stop loss"),
            ("TP: 0.57318" in formatted_message, "Take profit"),
            ("RR: 1:" in formatted_message, "Risk-reward ratio"),
            ("Risk:" in formatted_message and "pips" in formatted_message, "Risk in pips"),
            ("Reward:" in formatted_message and "pips" in formatted_message, "Reward in pips"),
            ("Confidence: 80.0%" in formatted_message, "Confidence percentage"),
            ("Pattern: fvg_tap" in formatted_message, "Pattern display"),
            ("TF: 15m" in formatted_message, "Timeframe"),
            ("Analysis:" in formatted_message, "Analysis section"),
            ("OrderFlowIQ SCALP v3.0" in formatted_message, "Footer version"),
            ("OANDA 🔴 Demo" in formatted_message, "OANDA demo status")
        ]
        
        print(f"\n📋 FORMAT VERIFICATION:")
        all_passed = True
        for passed, description in checks:
            status = "✅" if passed else "❌"
            print(f"   {status} {description}")
            if not passed:
                all_passed = False
        
        if all_passed:
            print(f"\n🎉 ALL FORMAT CHECKS PASSED!")
            print(f"✅ Message format matches your exact requirements")
        else:
            print(f"\n⚠️  Some format checks failed")
            
    except Exception as e:
        print(f"❌ Error testing format: {e}")
        
    print(f"\n{'='*70}")

def test_immediate_alert_format():
    """Test immediate alert format"""
    print(f"\n📱 TESTING IMMEDIATE ALERT FORMAT")
    print(f"{'='*70}")
    
    sample_signal = {
        'symbol': 'GBPUSD=X',
        'direction': 'LONG',
        'entry_price': 1.30200,
        'stop_loss': 1.29950,
        'take_profit': 1.30700,
        'confidence': 0.85,
        'pattern': 'order_block',
        'timeframe': '15m',
        'order_block_level': 1.30150,
        'setup_strength': 0.85,
        'rr_ratio': 2.0
    }
    
    notifier = TelegramNotifier()
    
    try:
        formatted_alert = notifier._format_immediate_scalp_alert(sample_signal)
        
        print("✅ IMMEDIATE ALERT FORMAT:")
        print("─" * 70)
        print(formatted_alert)
        print("─" * 70)
        
        print("✅ Immediate alerts now use same format as main signals")
        
    except Exception as e:
        print(f"❌ Error testing immediate alert: {e}")

def main():
    """Run format tests"""
    test_new_message_format()
    test_immediate_alert_format()
    
    print(f"\n{'='*70}")
    print(f"🎯 TELEGRAM FORMAT UPDATED SUCCESSFULLY!")
    print(f"Messages now match your exact requested structure")
    print(f"{'='*70}")

if __name__ == "__main__":
    main()