#!/usr/bin/env python3
"""
Test the new rich HTML table design for SCALP summary.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime

def create_rich_scalp_summary(scalp_signals):
    """Create a beautiful rich HTML summary table."""
    
    if not scalp_signals:
        return "⚡ <b>SCALP SUMMARY</b>\n\n❌ No SCALP signals detected this round."
    
    # Enhanced header with rich formatting
    current_time = datetime.now().strftime('%H:%M SGT')
    signal_count = len(scalp_signals)
    
    # Calculate stats for header
    long_count = sum(1 for s in scalp_signals if s.get('direction', '').upper() == 'LONG')
    short_count = signal_count - long_count
    avg_confidence = sum(s.get('confidence', 0) for s in scalp_signals) / signal_count
    
    # Create ultra-rich HTML table
    html = f"""🚀 <b>SCALP TRADING DASHBOARD</b> 🚀
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 <b>{signal_count} Active Signals</b> | ⏰ <b>{current_time}</b>
📊 <b>{long_count} LONG</b> • <b>{short_count} SHORT</b> • <b>{avg_confidence:.1f}% Avg</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<pre>
╔═══════════════════════════════════════════════════════════════════════════╗
║                          ⚡ SCALP OPPORTUNITIES ⚡                       ║
╠══════════════════════════════════════════════════════════════════════════╣
║  SYMBOL  │  SIGNAL  │  ENTRY   │   SL    │   TP    │  CONF  │    SETUP   ║
╠══════════┼══════════┼══════════┼═════════┼═════════┼════════┼════════════╣"""

    # Process each signal with ultra-rich formatting
    for i, signal in enumerate(scalp_signals):
        # Format symbol (convert EURUSD=X to EUR/USD)
        symbol = signal.get('symbol', 'N/A')
        if '=' in symbol:
            symbol = symbol.split('=')[0]
        if len(symbol) == 6:  # Currency pairs like EURUSD
            symbol = f"{symbol[:3]}/{symbol[3:]}"
        elif symbol.startswith('GC'):  # Gold futures
            symbol = "GOLD"
        
        # Format direction with rich color indicators
        direction = signal.get('direction', 'N/A').upper()
        if direction == "LONG":
            signal_display = "🟢🚀 LONG"
        else:
            signal_display = "🔴📉 SHORT"
        
        # Format prices with appropriate precision
        entry = signal.get('entry_price', 0)
        sl = signal.get('stop_loss', 0)
        tp = signal.get('take_profit', 0)
        confidence = signal.get('confidence', 0)
        
        # Determine decimal places based on symbol type
        if 'JPY' in symbol or symbol == 'GOLD':
            decimals = 2
        else:
            decimals = 4
        
        entry_str = f"{entry:.{decimals}f}"
        sl_str = f"{sl:.{decimals}f}"
        tp_str = f"{tp:.{decimals}f}"
        
        # Rich confidence display with multiple emojis
        if confidence >= 90:
            conf_display = f"🔥💎{confidence:.0f}%"
        elif confidence >= 85:
            conf_display = f"🔥⭐{confidence:.0f}%"
        elif confidence >= 75:
            conf_display = f"⭐✨{confidence:.0f}%"
        else:
            conf_display = f"✅💫{confidence:.0f}%"
        
        # Pattern name (shortened but with emoji)
        pattern = signal.get('pattern', 'N/A')
        if 'bullish' in pattern.lower() or 'long' in pattern.lower():
            pattern_emoji = "📈"
        elif 'bearish' in pattern.lower() or 'short' in pattern.lower():
            pattern_emoji = "📉"
        else:
            pattern_emoji = "⚡"
            
        if len(pattern) > 10:
            pattern_display = f"{pattern_emoji}{pattern[:7]}..."
        else:
            pattern_display = f"{pattern_emoji}{pattern}"
        
        # Add ultra-formatted row
        html += f"""
║ {symbol:^8} │ {signal_display:^8} │ {entry_str:^8} │ {sl_str:^7} │ {tp_str:^7} │ {conf_display:^6} │ {pattern_display:<10} ║"""
        
        # Add beautiful separator between rows (except last)
        if i < len(scalp_signals) - 1:
            html += """
╟──────────┼──────────┼──────────┼─────────┼─────────┼────────┼────────────╢"""
    
    # Close table with rich footer
    html += """
╚══════════╧══════════╧══════════╧═════════╧═════════╧════════╧════════════╝
</pre>

💎 <b>Premium Insights:</b>
• 🎯 Risk/Reward: Optimized 1:1.5+ setups
• ⚡ Execution: 5-minute precision entries
• 🎪 Timing: Peak session opportunities
• 🧠 AI: Smart Market Structure analysis

⚠️ <b>Trading Alert:</b> <i>Scalping requires lightning-fast execution and strict risk control</i>

🤖 <b>SMC SCALP Engine v2.0</b> • 🔥 <b>Live Market Analysis</b> • 💎 <b>Premium Signals</b>"""
    
    return html

# Test with sample data
if __name__ == "__main__":
    sample_signals = [
        {
            'symbol': 'EURUSD=X',
            'direction': 'long',
            'confidence': 87.5,
            'entry_price': 1.0850,
            'stop_loss': 1.0820,
            'take_profit': 1.0900,
            'pattern': 'Bullish Order Block'
        },
        {
            'symbol': 'GBPUSD=X',
            'direction': 'short',
            'confidence': 92.3,
            'entry_price': 1.2650,
            'stop_loss': 1.2680,
            'take_profit': 1.2600,
            'pattern': 'Bearish Imbalance'
        },
        {
            'symbol': 'USDJPY=X',
            'direction': 'long',
            'confidence': 78.8,
            'entry_price': 157.50,
            'stop_loss': 157.20,
            'take_profit': 158.00,
            'pattern': 'SMC Reversal'
        }
    ]
    
    rich_table = create_rich_scalp_summary(sample_signals)
    print("RICH SCALP SUMMARY TABLE:")
    print("=" * 80)
    print(rich_table)
    print("=" * 80)
    print("\nThis shows how the new rich table will look in Telegram!")
    print("Much more professional and visually appealing! 🎉")