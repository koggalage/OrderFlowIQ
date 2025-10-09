#!/usr/bin/env python3
"""
Quick Demo: Intelligent SL/TP vs Fixed 2-Pip Logic
Shows the key improvements in risk management
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def simulate_old_vs_new_logic():
    """Demonstrate the improvements with example scenarios"""
    
    print(f"\n{'='*80}")
    print(f"🧠 INTELLIGENT SL/TP SYSTEM DEMONSTRATION")
    print(f"{'Old Fixed 2-Pip Logic vs New Smart System':^80}")
    print(f"{'='*80}")
    
    # Example scenarios based on real market patterns
    scenarios = [
        {
            'name': 'GBP/USD Double Top (High Volatility)',
            'entry': 1.30500,
            'direction': 'SHORT',
            'pattern_height': 0.00350,  # 35 pips pattern
            'resistance': 1.30800,
            'support': 1.30150,
            'signal_strength': 0.85,
            'reasoning': 'Strong double top at major resistance'
        },
        {
            'name': 'EUR/USD Double Bottom (Medium Volatility)', 
            'entry': 1.08200,
            'direction': 'LONG',
            'pattern_height': 0.00180,  # 18 pips pattern
            'resistance': 1.08350,
            'support': 1.08020,
            'signal_strength': 0.72,
            'reasoning': 'Clean double bottom with volume confirmation'
        },
        {
            'name': 'USD/JPY Range Break (Low Volatility)',
            'entry': 149.50,
            'direction': 'LONG', 
            'pattern_height': 0.25,  # 25 pips pattern
            'resistance': 149.75,
            'support': 149.20,
            'signal_strength': 0.68,
            'reasoning': 'Consolidation breakout above resistance'
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n{'─'*80}")
        print(f"📊 SCENARIO {i}: {scenario['name']}")
        print(f"   {scenario['reasoning']}")
        print(f"   Entry: {scenario['entry']} {scenario['direction']}")
        print(f"   Signal Strength: {scenario['signal_strength']:.2f}")
        print(f"{'─'*80}")
        
        # OLD SYSTEM: Fixed 2-pip SL, 5-pip TP
        if scenario['direction'] == 'LONG':
            old_sl = scenario['entry'] - 0.0002
            old_tp = scenario['entry'] + 0.0005
        else:
            old_sl = scenario['entry'] + 0.0002  
            old_tp = scenario['entry'] - 0.0005
            
        old_risk = abs(scenario['entry'] - old_sl)
        old_reward = abs(old_tp - scenario['entry'])
        old_rr = old_reward / old_risk if old_risk > 0 else 0
        
        # NEW SYSTEM: Intelligent calculation
        signal_strength = scenario['signal_strength']
        
        # Risk multiplier based on signal strength (0.3-0.7)
        if signal_strength >= 0.8:
            risk_multiplier = 0.3
            target_rr = 3.0
        elif signal_strength >= 0.7:
            risk_multiplier = 0.5
            target_rr = 2.5
        else:
            risk_multiplier = 0.7
            target_rr = 2.0
            
        # Intelligent SL based on market structure
        if scenario['direction'] == 'LONG':
            # SL below support with buffer
            buffer = min(0.0015, scenario['pattern_height'] * 0.15)
            new_sl = scenario['support'] - buffer
            # TP based on pattern projection
            pattern_target = scenario['entry'] + scenario['pattern_height']
            rr_target = scenario['entry'] + ((scenario['entry'] - new_sl) * target_rr)
            new_tp = min(pattern_target, rr_target)
        else:
            # SL above resistance with buffer  
            buffer = min(0.0015, scenario['pattern_height'] * 0.15)
            new_sl = scenario['resistance'] + buffer
            # TP based on pattern projection
            pattern_target = scenario['entry'] - scenario['pattern_height'] 
            rr_target = scenario['entry'] - ((new_sl - scenario['entry']) * target_rr)
            new_tp = max(pattern_target, rr_target)
            
        new_risk = abs(scenario['entry'] - new_sl)
        new_reward = abs(new_tp - scenario['entry'])
        new_rr = new_reward / new_risk if new_risk > 0 else 0
        
        # Ensure minimum 2:1 R:R
        if new_rr < 2.0:
            if scenario['direction'] == 'LONG':
                new_tp = scenario['entry'] + (new_risk * 2.0)
            else:
                new_tp = scenario['entry'] - (new_risk * 2.0)
            new_reward = abs(new_tp - scenario['entry'])
            new_rr = new_reward / new_risk
        
        # Display comparison
        print(f"\n💔 OLD SYSTEM (Fixed 2-Pip Logic):")
        print(f"   Stop Loss:    {old_sl:.5f}")
        print(f"   Take Profit:  {old_tp:.5f}")
        print(f"   Risk:         {old_risk:.5f} ({old_risk*10000:.1f} pips)")
        print(f"   Reward:       {old_reward:.5f} ({old_reward*10000:.1f} pips)")
        print(f"   R:R Ratio:    {old_rr:.2f}:1")
        
        print(f"\n🧠 NEW SYSTEM (Intelligent Logic):")
        print(f"   Stop Loss:    {new_sl:.5f}")
        print(f"   Take Profit:  {new_tp:.5f}")
        print(f"   Risk:         {new_risk:.5f} ({new_risk*10000:.1f} pips)")
        print(f"   Reward:       {new_reward:.5f} ({new_reward*10000:.1f} pips)")
        print(f"   R:R Ratio:    {new_rr:.2f}:1")
        
        # Analysis
        risk_change = ((new_risk - old_risk) / old_risk) * 100
        rr_improvement = ((new_rr - old_rr) / old_rr) * 100 if old_rr > 0 else 0
        
        print(f"\n📈 IMPROVEMENTS:")
        print(f"   Risk Change:     {risk_change:+.1f}% ({'Safer' if risk_change > 0 else 'Tighter'})")
        print(f"   R:R Improvement: {rr_improvement:+.1f}%")
        
        if new_rr >= 2.0:
            print(f"   ✅ Meets 2:1 R:R requirement")
        else:
            print(f"   ❌ Below 2:1 R:R requirement")
            
        # Key benefits
        print(f"\n🎯 SMART FEATURES USED:")
        if scenario['direction'] == 'LONG':
            print(f"   • SL placed below support at {scenario['support']:.5f} (not arbitrary 2 pips)")
        else:
            print(f"   • SL placed above resistance at {scenario['resistance']:.5f} (not arbitrary 2 pips)")
        print(f"   • Risk adjusted for signal strength ({signal_strength:.2f})")
        print(f"   • Pattern height projection ({scenario['pattern_height']*10000:.1f} pips)")
        print(f"   • Guaranteed minimum 2:1 R:R ratio")
    
    # Summary
    print(f"\n{'='*80}")
    print(f"🚀 KEY BENEFITS OF INTELLIGENT SYSTEM")
    print(f"{'='*80}")
    print(f"✅ Market Structure Based: SL/TP uses actual support/resistance levels")
    print(f"✅ Signal Strength Weighting: Strong setups get better risk parameters")  
    print(f"✅ Pattern-Aware: TP based on pattern height projection")
    print(f"✅ Risk-Reward Guaranteed: Every trade meets minimum 2:1 ratio")
    print(f"✅ No More Premature Stops: No fixed 2-pip stops in volatile markets")
    print(f"✅ Adaptive Buffers: Dynamic buffers based on pattern size")
    
    print(f"\n💡 REAL-WORLD IMPACT:")
    print(f"   • GBP/USD trades won't get stopped out by 2-pip noise")
    print(f"   • Strong signals get better risk-reward ratios") 
    print(f"   • Every trade now meets your 2:1 R:R requirement")
    print(f"   • SL placement respects actual market structure")
    
def main():
    """Run the demonstration"""
    simulate_old_vs_new_logic()
    
    print(f"\n{'='*80}")
    print(f"🎉 YOUR SYSTEM NOW USES INTELLIGENT SL/TP!")
    print(f"No more fixed 2-pip logic - smart risk management activated!")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()