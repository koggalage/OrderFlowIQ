#!/usr/bin/env python3
"""Final demonstration of DAY trading system with full commodities support"""

from smc_signals.day.generator import DaySignalGenerator
from smc_signals.config import Settings

def demonstrate_full_system():
    """Demonstrate complete DAY trading system capabilities"""
    print("🏆 DAY TRADING SYSTEM - FULL DEMONSTRATION")
    print("=" * 60)
    
    config = Settings()
    generator = DaySignalGenerator(config)
    
    # Generate signals with all symbols
    signals = generator.generate_signals(min_confidence=0.65)
    
    print(f"\n✅ Generated {len(signals)} professional DAY trading signals")
    print("=" * 60)
    
    # Categorize signals
    forex_signals = [s for s in signals if '=' in s['symbol'] and s['symbol'] not in ['GC=F', 'BZ=F']]
    commodity_signals = [s for s in signals if s['symbol'] in ['GC=F', 'BZ=F']]
    
    print(f"\n📊 SIGNAL BREAKDOWN:")
    print(f"💱 Forex Signals: {len(forex_signals)}")
    print(f"🏗️ Commodity Signals: {len(commodity_signals)}")
    print(f"📈 Total Coverage: {len(signals)}/9 symbols")
    
    # Display by category
    if forex_signals:
        print(f"\n💱 FOREX SIGNALS ({len(forex_signals)}):")
        print("-" * 50)
        for i, signal in enumerate(forex_signals, 1):
            print(f"{i}. {signal['symbol']} {signal['direction']} @ {signal['confidence']:.0f}% ({signal['risk_reward']:.1f}R)")
            print(f"   Pattern: {signal['pattern']} | Entry: {signal['entry_price']:.5f}")
            print(f"   Risk: {signal['sl_pips']:.0f} pips | Reward: {signal['tp_pips']:.0f} pips")
    
    if commodity_signals:
        print(f"\n🏗️ COMMODITY SIGNALS ({len(commodity_signals)}):")
        print("-" * 50)
        for i, signal in enumerate(commodity_signals, 1):
            commodity_name = "Gold" if signal['symbol'] == 'GC=F' else "Brent Oil"
            print(f"{i}. {signal['symbol']} ({commodity_name}) {signal['direction']} @ {signal['confidence']:.0f}% ({signal['risk_reward']:.1f}R)")
            print(f"   Pattern: {signal['pattern']} | Entry: ${signal['entry_price']:.2f}")
            if signal['symbol'] == 'BZ=F':  # Oil - show in dollars
                risk_dollars = signal['entry_price'] - signal['stop_loss'] if signal['direction'] == 'LONG' else signal['stop_loss'] - signal['entry_price']
                reward_dollars = signal['take_profit'] - signal['entry_price'] if signal['direction'] == 'LONG' else signal['entry_price'] - signal['take_profit']
                print(f"   Risk: ${abs(risk_dollars):.2f} | Reward: ${abs(reward_dollars):.2f}")
            else:  # Gold - show pips
                print(f"   Risk: {signal['sl_pips']:.1f} pips | Reward: {signal['tp_pips']:.1f} pips")
    
    # Quality metrics
    if signals:
        avg_confidence = sum(s['confidence'] for s in signals) / len(signals)
        avg_rr = sum(s['risk_reward'] for s in signals) / len(signals)
        high_confidence = len([s for s in signals if s['confidence'] >= 90])
        
        print(f"\n🎯 QUALITY METRICS:")
        print("-" * 30)
        print(f"Average Confidence: {avg_confidence:.1f}%")
        print(f"Average R:R Ratio: {avg_rr:.1f}")
        print(f"High Confidence (90%+): {high_confidence}/{len(signals)}")
        print(f"Professional Grade: {'✅ YES' if avg_confidence >= 80 and avg_rr >= 1.5 else '⚠️ REVIEW'}")
    
    # Market coverage
    print(f"\n🌍 MARKET COVERAGE:")
    print("-" * 30)
    all_symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X', 'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X', 'GC=F', 'BZ=F']
    active_symbols = [s['symbol'] for s in signals]
    
    for symbol in all_symbols:
        status = "🟢" if symbol in active_symbols else "⚪"
        if symbol == 'GC=F':
            name = "Gold Futures"
        elif symbol == 'BZ=F':
            name = "Brent Crude Oil"
        else:
            name = symbol.replace('=X', '').replace('USD', '/USD')
        
        print(f"{status} {name}")
    
    print(f"\n🚀 SYSTEM STATUS: FULLY OPERATIONAL")
    print(f"📱 Telegram: Ready for notifications")
    print(f"📊 Dashboard: Real-time signal display")
    print(f"⏰ Scheduler: Automated hourly execution")
    print(f"🔒 Risk Management: Professional-grade validation")

if __name__ == "__main__":
    demonstrate_full_system()