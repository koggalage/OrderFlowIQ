#!/usr/bin/env python3
"""Demo the improved DAY signal Telegram formatting with message splitting."""

import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.config import get_settings


def demo_improved_day_telegram():
    """Demonstrate the improved DAY signal Telegram formatting."""
    print("🎯 DAY SIGNAL TELEGRAM - IMPROVED FORMATTING DEMO")
    print("=" * 70)
    print()
    
    # Create sample DAY signals for demonstration
    sample_signals = [
        {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'confidence': 95.0,
            'entry_price': 1.17786,
            'stop_loss': 1.17206,
            'take_profit': 1.18945,
            'rr_ratio': 2.0,
            'pattern': 'bos_4h_1h_confluence',
            'timeframe': '1h',
            'reasoning': '4H context confirms bos_4h_1h_confluence setup with bos_4h_bullish, swing_high_break, above_4h_ma20, strong momentum'
        },
        {
            'symbol': 'GBPUSD=X',
            'direction': 'LONG',
            'confidence': 95.0,
            'entry_price': 1.34720,
            'stop_loss': 1.34162,
            'take_profit': 1.35837,
            'rr_ratio': 2.0,
            'pattern': 'bos_4h_1h_confluence',
            'timeframe': '1h',
            'reasoning': '4H context confirms bos_4h_1h_confluence setup with bos_4h_bullish, swing_high_break, above_4h_ma20, momentum building'
        },
        {
            'symbol': 'USDJPY=X',
            'direction': 'SHORT',
            'confidence': 95.0,
            'entry_price': 147.21001,
            'stop_loss': 148.22600,
            'take_profit': 145.17802,
            'rr_ratio': 2.0,
            'pattern': 'bos_4h_1h_confluence',
            'timeframe': '1h',
            'reasoning': '4H context confirms bos_4h_1h_confluence setup with bos_4h_bearish, swing_low_break, below_4h_ma20, weakening momentum'
        },
        {
            'symbol': 'USDCHF=X',
            'direction': 'SHORT',
            'confidence': 95.0,
            'entry_price': 0.79346,
            'stop_loss': 0.79857,
            'take_profit': 0.78324,
            'rr_ratio': 2.0,
            'pattern': 'bos_4h_1h_confluence',
            'timeframe': '1h',
            'reasoning': '4H context confirms bos_4h_1h_confluence setup with bos_4h_bearish, swing_low_break, below_4h_ma20, selling pressure'
        },
        {
            'symbol': 'AUDUSD=X',
            'direction': 'LONG',
            'confidence': 85.0,
            'entry_price': 0.66129,
            'stop_loss': 0.65417,
            'take_profit': 0.67196,
            'rr_ratio': 1.5,
            'pattern': 'double_bottom',
            'timeframe': '1h',
            'reasoning': '4H context confirms double_bottom setup with double_bottom_4h, neckline_break, above_ma20. 1H execution with confirmation'
        },
        {
            'symbol': 'NZDUSD=X',
            'direction': 'LONG',
            'confidence': 95.0,
            'entry_price': 0.58116,
            'stop_loss': 0.57884,
            'take_profit': 0.58580,
            'rr_ratio': 2.0,
            'pattern': 'bos_4h_1h_confluence',
            'timeframe': '1h',
            'reasoning': '4H context confirms bos_4h_1h_confluence setup with bos_4h_bullish, swing_high_break, above_4h_ma20, strong buying interest'
        },
        {
            'symbol': 'BZ=F',
            'direction': 'LONG',
            'confidence': 70.0,
            'entry_price': 66.41000,
            'stop_loss': 64.80634,
            'take_profit': 68.81550,
            'rr_ratio': 1.5,
            'pattern': 'falling_wedge',
            'timeframe': '1h',
            'reasoning': '4H context confirms falling_wedge setup with falling_wedge_4h, resistance_break. 1H execution with bullish breakout'
        },
        {
            'symbol': 'GC=F',
            'direction': 'SHORT',
            'confidence': 80.0,
            'entry_price': 2650.50,
            'stop_loss': 2670.00,
            'take_profit': 2612.00,
            'rr_ratio': 2.0,
            'pattern': 'head_and_shoulders',
            'timeframe': '1h',
            'reasoning': '4H context confirms head_and_shoulders setup with neckline_break, volume_confirmation, below_ma20, bearish momentum'
        },
        {
            'symbol': 'USDCAD=X',
            'direction': 'SHORT',
            'confidence': 75.0,
            'entry_price': 1.38450,
            'stop_loss': 1.39200,
            'take_profit': 1.36950,
            'rr_ratio': 2.0,
            'pattern': 'triple_top',
            'timeframe': '1h',
            'reasoning': '4H context confirms triple_top setup with resistance_rejection, divergence_signals, below_ma20, selling pressure building'
        }
    ]
    
    # Create notifier and format the message
    config = get_settings()
    notifier = TelegramNotifier(config, signal_type="DAY")
    
    # Test the new formatting
    message = notifier._format_day_summary(sample_signals)
    
    print("📱 IMPROVED DAY SIGNAL MESSAGE:")
    print("-" * 70)
    print(message)
    print("-" * 70)
    print()
    
    # Message analysis
    print("📊 MESSAGE ANALYSIS:")
    print(f"   📊 Total Signals: {len(sample_signals)}")
    print(f"   📏 Message Length: {len(message):,} characters")
    print(f"   🎯 Character Limit: {'✅ Within 4096' if len(message) <= 4096 else '❌ Exceeds 4096'}")
    print(f"   📄 Lines: {message.count(chr(10)) + 1}")
    print()
    
    # Signal breakdown
    forex_signals = [s for s in sample_signals if not any(x in s['symbol'] for x in ['GC=F', 'BZ=F'])]
    commodity_signals = [s for s in sample_signals if any(x in s['symbol'] for x in ['GC=F', 'BZ=F'])]
    long_signals = [s for s in sample_signals if s['direction'] == 'LONG']
    short_signals = [s for s in sample_signals if s['direction'] == 'SHORT']
    
    print("🎯 SIGNAL BREAKDOWN:")
    print(f"   💱 Forex: {len(forex_signals)} signals")
    print(f"   🏗️ Commodities: {len(commodity_signals)} signals")
    print(f"   📈 LONG: {len(long_signals)} signals")
    print(f"   📉 SHORT: {len(short_signals)} signals")
    avg_confidence = sum(s['confidence'] for s in sample_signals) / len(sample_signals)
    print(f"   ⭐ Avg Confidence: {avg_confidence:.1f}%")
    print()
    
    # Key improvements
    print("🚀 KEY IMPROVEMENTS IMPLEMENTED:")
    print()
    print("✅ COMPLETE SIGNAL COVERAGE:")
    print("   • 🎯 ALL 9 signals shown (no '...and X more' truncation)")
    print("   • 💰 Proper units: pips for forex, $ for commodities")
    print("   • 📊 Risk/Reward calculations in appropriate units")
    print("   • 🎨 Clean signal numbering (#1, #2, etc.)")
    print()
    print("✅ REMOVED UNNECESSARY SECTIONS:")
    print("   • ❌ Summary table with symbols/directions")
    print("   • ❌ '6 Active Signals | 15:13 SGT' header")
    print("   • ❌ '4 LONG 2 SHORT 93.3% Avg' stats")
    print("   • ✅ Clean detection time only")
    print()
    print("✅ IMPROVED BRANDING:")
    print("   • 🎯 OrderFlowIQ v2.0 (instead of SMC DAY Engine)")
    print("   • 🟠 Professional LIVE status indicator")
    print("   • 📱 Optimized for mobile viewing")
    print()
    print("✅ TELEGRAM OPTIMIZATION:")
    print("   • 📏 Smart character limit handling (4096 max)")
    print("   • 🔄 Automatic message splitting if needed")
    print("   • ⚡ Fast formatting for real-time delivery")
    print("   • 📱 Mobile-friendly layout")
    print()
    
    print("💡 USAGE NOTES:")
    print("   • Each signal includes full trade details")
    print("   • Risk/Reward shown in appropriate units")
    print("   • Pattern and analysis information included")
    print("   • No artificial truncation or 'see dashboard' messages")
    print("   • Ready for production Telegram delivery")


if __name__ == "__main__":
    demo_improved_day_telegram()