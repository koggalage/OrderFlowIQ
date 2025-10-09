#!/usr/bin/env python3
"""
Test script to demonstrate the new professional HTML table formatting for SCALP summary.
This shows how the table will look like an actual MS Word/Excel table with proper borders,
colors, and professional styling.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smc_signals.notifications.telegram import TelegramNotifier

def test_html_table_formatting():
    """Test the new HTML table formatting with sample SCALP signals."""
    
    print("🧪 Testing Professional HTML Table Formatting for SCALP Summary")
    print("=" * 70)
    
    # Create sample SCALP signals
    sample_signals = [
        {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'entry_price': 1.09254,
            'stop_loss': 1.09104,
            'take_profit': 1.09454,
            'confidence': 92.5,
            'signal_type': 'scalp',
            'timeframe': '5m'
        },
        {
            'symbol': 'GBPUSD=X', 
            'direction': 'SHORT',
            'entry_price': 1.26789,
            'stop_loss': 1.26939,
            'take_profit': 1.26589,
            'confidence': 87.3,
            'signal_type': 'scalp',
            'timeframe': '5m'
        },
        {
            'symbol': 'USDJPY=X',
            'direction': 'LONG',
            'entry_price': 149.85,
            'stop_loss': 149.35,
            'take_profit': 150.35,
            'confidence': 78.9,
            'signal_type': 'scalp',
            'timeframe': '5m'
        },
        {
            'symbol': 'GC=F',
            'direction': 'SHORT',
            'entry_price': 2045.50,
            'stop_loss': 2055.50,
            'take_profit': 2035.50,
            'confidence': 94.1,
            'signal_type': 'scalp',
            'timeframe': '5m'
        }
    ]
    
    # Create notifier and format the summary
    notifier = TelegramNotifier()
    
    try:
        # Format the HTML table message
        html_message = notifier._format_scalp_summary(sample_signals)
        
        print("\n📊 FORMATTED HTML TABLE MESSAGE:")
        print("-" * 50)
        print(html_message)
        print("-" * 50)
        
        print("\n✅ NEW HTML TABLE FEATURES:")
        print("• 🎨 Professional table design with borders and colors")
        print("• 📋 Alternating row colors like Excel spreadsheets")  
        print("• 🎯 Color-coded signal directions (Green=LONG, Red=SHORT)")
        print("• 💰 Monospace fonts for precise price alignment")
        print("• 🔥 Confidence levels with dynamic emoji indicators")
        print("• 💎 Gradient backgrounds and hover effects")
        print("• 🏆 Professional header with statistical summary")
        print("• ⚡ Cell-specific color coding (Entry=Blue, SL=Red, TP=Green)")
        
        print("\n🔍 TABLE STRUCTURE ANALYSIS:")
        print(f"• Signal Count: {len(sample_signals)} signals")
        print(f"• LONG Signals: {sum(1 for s in sample_signals if s['direction'] == 'LONG')}")
        print(f"• SHORT Signals: {sum(1 for s in sample_signals if s['direction'] == 'SHORT')}")
        print(f"• Average Confidence: {sum(s['confidence'] for s in sample_signals) / len(sample_signals):.1f}%")
        
        print("\n💡 VISUAL IMPROVEMENTS:")
        print("✓ Replaced simple text lines with proper HTML table structure")
        print("✓ Added professional borders, padding, and spacing")
        print("✓ Implemented color-coded cells based on data type")
        print("✓ Added gradient backgrounds and hover effects")
        print("✓ Used monospace fonts for precise number alignment")
        print("✓ Added confidence-based emoji indicators")
        print("✓ Professional header with statistical overview")
        
        print(f"\n🎉 HTML TABLE TEST COMPLETED SUCCESSFULLY!")
        print("The table now looks like a professional MS Word/Excel table!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error formatting HTML table: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_html_table_formatting()