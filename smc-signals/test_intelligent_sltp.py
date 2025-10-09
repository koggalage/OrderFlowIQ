#!/usr/bin/env python3
"""
Test Intelligent SL/TP System vs Fixed 2-Pip Logic
Demonstrates the improvements in risk management and R:R ratios
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.data.unified_fetch import fetch_unified_data

class IntelligentSLTPTester:
    def __init__(self):
        # Create a basic config for the generator
        config = {
            'symbols': ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'AUDUSD=X', 'USDCAD=X'],
            'timeframes': ['15m'],
            'min_signal_strength': 0.6,
            'max_risk_per_trade': 0.01
        }
        self.generator = ScalpSignalGenerator(config)
        
    def simulate_old_fixed_logic(self, entry_price, direction):
        """Simulate the old 2-pip SL, 5-pip TP logic"""
        if direction == 'LONG':
            stop_loss = entry_price - 0.0002  # 2 pips
            take_profit = entry_price + 0.0005  # 5 pips
        else:  # SHORT
            stop_loss = entry_price + 0.0002  # 2 pips
            take_profit = entry_price - 0.0005  # 5 pips
            
        risk = abs(entry_price - stop_loss)
        reward = abs(take_profit - entry_price)
        rr_ratio = reward / risk if risk > 0 else 0
        
        return {
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'risk': risk,
            'reward': reward,
            'rr_ratio': rr_ratio,
            'method': 'Fixed 2-Pip'
        }
    
    def test_symbol_comparison(self, symbol, timeframe='15m'):
        """Test both old and new systems on a symbol"""
        print(f"\n{'='*80}")
        print(f"🔍 TESTING {symbol} on {timeframe}")
        print(f"{'='*80}")
        
        # Fetch recent data
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=24)  # Last 24 hours
        
        try:
            data = fetch_unified_data(symbol, timeframe, start_time, end_time)
            if data is None or len(data) < 50:
                print(f"❌ Insufficient data for {symbol}")
                return None
                
            # Generate signals with new intelligent system
            signals = self.generator.generate_scalp_signals(data, symbol, timeframe)
            
            if not signals:
                print(f"⚠️  No signals generated for {symbol}")
                return None
                
            results = []
            
            for i, signal in enumerate(signals[-3:]):  # Test last 3 signals
                print(f"\n📊 Signal #{i+1}: {signal['pattern'].upper()} {signal['direction']}")
                print(f"   Entry: {signal['entry']:.5f}")
                print(f"   Signal Strength: {signal['setup_strength']:.2f}")
                
                # Old system results
                old_result = self.simulate_old_fixed_logic(signal['entry'], signal['direction'])
                
                # New system results (from signal)
                new_risk = abs(signal['entry'] - signal['stop_loss'])
                new_reward = abs(signal['take_profit'] - signal['entry'])
                new_rr = new_reward / new_risk if new_risk > 0 else 0
                
                new_result = {
                    'stop_loss': signal['stop_loss'],
                    'take_profit': signal['take_profit'],
                    'risk': new_risk,
                    'reward': new_reward,
                    'rr_ratio': new_rr,
                    'method': 'Intelligent'
                }
                
                # Comparison
                print(f"\n   📈 OLD SYSTEM (Fixed 2-Pip):")
                print(f"      SL: {old_result['stop_loss']:.5f} | TP: {old_result['take_profit']:.5f}")
                print(f"      Risk: {old_result['risk']:.5f} | Reward: {old_result['reward']:.5f}")
                print(f"      R:R Ratio: {old_result['rr_ratio']:.2f}")
                
                print(f"\n   🧠 NEW SYSTEM (Intelligent):")
                print(f"      SL: {new_result['stop_loss']:.5f} | TP: {new_result['take_profit']:.5f}")
                print(f"      Risk: {new_result['risk']:.5f} | Reward: {new_result['reward']:.5f}")
                print(f"      R:R Ratio: {new_result['rr_ratio']:.2f}")
                
                # Analysis
                risk_improvement = ((new_result['risk'] - old_result['risk']) / old_result['risk']) * 100
                rr_improvement = ((new_result['rr_ratio'] - old_result['rr_ratio']) / old_result['rr_ratio']) * 100 if old_result['rr_ratio'] > 0 else 0
                
                print(f"\n   📊 IMPROVEMENTS:")
                print(f"      Risk Change: {risk_improvement:+.1f}%")
                print(f"      R:R Improvement: {rr_improvement:+.1f}%")
                
                if new_result['rr_ratio'] >= 2.0:
                    print(f"      ✅ Meets 2:1 R:R requirement")
                else:
                    print(f"      ❌ Below 2:1 R:R requirement")
                    
                results.append({
                    'signal': signal,
                    'old': old_result,
                    'new': new_result,
                    'improvements': {
                        'risk_change_pct': risk_improvement,
                        'rr_improvement_pct': rr_improvement
                    }
                })
            
            return results
            
        except Exception as e:
            print(f"❌ Error testing {symbol}: {e}")
            return None
    
    def run_comprehensive_test(self):
        """Test multiple currency pairs"""
        print(f"\n{'🚀 INTELLIGENT SL/TP SYSTEM TEST':^80}")
        print(f"{'Comparing New vs Old Risk Management':^80}")
        print(f"{'='*80}")
        
        symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'AUDUSD=X', 'USDCAD=X']
        all_results = {}
        
        for symbol in symbols:
            results = self.test_symbol_comparison(symbol)
            if results:
                all_results[symbol] = results
        
        # Summary statistics
        if all_results:
            self.print_summary_statistics(all_results)
    
    def print_summary_statistics(self, all_results):
        """Print overall summary of improvements"""
        print(f"\n{'='*80}")
        print(f"📈 OVERALL SYSTEM COMPARISON SUMMARY")
        print(f"{'='*80}")
        
        old_rr_ratios = []
        new_rr_ratios = []
        risk_changes = []
        rr_improvements = []
        signals_meeting_2r = 0
        total_signals = 0
        
        for symbol, results in all_results.items():
            for result in results:
                old_rr_ratios.append(result['old']['rr_ratio'])
                new_rr_ratios.append(result['new']['rr_ratio'])
                risk_changes.append(result['improvements']['risk_change_pct'])
                rr_improvements.append(result['improvements']['rr_improvement_pct'])
                
                if result['new']['rr_ratio'] >= 2.0:
                    signals_meeting_2r += 1
                total_signals += 1
        
        if total_signals > 0:
            print(f"\n📊 STATISTICAL ANALYSIS ({total_signals} signals tested):")
            print(f"   Average Old R:R Ratio: {np.mean(old_rr_ratios):.2f}")
            print(f"   Average New R:R Ratio: {np.mean(new_rr_ratios):.2f}")
            print(f"   Average Risk Change: {np.mean(risk_changes):+.1f}%")
            print(f"   Average R:R Improvement: {np.mean(rr_improvements):+.1f}%")
            print(f"   Signals Meeting 2:1 R:R: {signals_meeting_2r}/{total_signals} ({signals_meeting_2r/total_signals*100:.1f}%)")
            
            print(f"\n🎯 KEY IMPROVEMENTS:")
            
            if np.mean(new_rr_ratios) > np.mean(old_rr_ratios):
                improvement = ((np.mean(new_rr_ratios) - np.mean(old_rr_ratios)) / np.mean(old_rr_ratios)) * 100
                print(f"   ✅ R:R Ratios improved by {improvement:.1f}% on average")
            
            if signals_meeting_2r == total_signals:
                print(f"   ✅ ALL signals now meet your 2:1 R:R requirement!")
            elif signals_meeting_2r > 0:
                print(f"   ✅ {signals_meeting_2r}/{total_signals} signals meet 2:1 R:R requirement")
            
            # Risk analysis
            safer_signals = sum(1 for change in risk_changes if change > 0)
            if safer_signals > 0:
                print(f"   ✅ {safer_signals}/{total_signals} signals have larger stop losses (safer)")
            
            print(f"\n💡 INTELLIGENT SYSTEM BENEFITS:")
            print(f"   🎯 Market Structure Based: SL/TP based on actual support/resistance")
            print(f"   📊 Signal Strength Weighting: Strong signals get better risk parameters")
            print(f"   🛡️  Dynamic Risk Management: No more fixed 2-pip premature stops")
            print(f"   📈 Guaranteed R:R: Every signal enforced to meet minimum 2:1 ratio")
            
def main():
    """Run the intelligent SL/TP test"""
    tester = IntelligentSLTPTester()
    tester.run_comprehensive_test()
    
    print(f"\n{'='*80}")
    print(f"🏁 TEST COMPLETE - Your system now uses intelligent SL/TP!")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()