#!/usr/bin/env python3
"""
Test and fix Risk-Reward (RR) calculation issues
"""

from smc_signals.day.generator import DaySignalGenerator
from smc_signals.day.patterns import DayPatternDetector
from smc_signals.config import Settings

def test_rr_calculation():
    """Test Risk-Reward calculation with exact values from user's signal"""
    print("🔧 TESTING RISK-REWARD CALCULATION ISSUE")
    print("=" * 55)
    
    # Test with user's exact signal values
    entry = 1.17440
    sl = 1.17493    # Higher than entry = SHORT signal
    tp = 1.17307    # Lower than entry = SHORT signal
    
    print(f"📊 User's Signal Analysis:")
    print(f"Entry: {entry:.5f}")
    print(f"SL: {sl:.5f}")
    print(f"TP: {tp:.5f}")
    print()
    
    # Manual calculation for SHORT signal
    print("🔍 Manual RR Calculation (SHORT):")
    
    # For SHORT: Risk = SL - Entry, Reward = Entry - TP
    risk_amount = sl - entry
    reward_amount = entry - tp
    
    print(f"Risk Amount: {sl:.5f} - {entry:.5f} = {risk_amount:.5f}")
    print(f"Reward Amount: {entry:.5f} - {tp:.5f} = {reward_amount:.5f}")
    
    # Convert to pips (EURUSD has 0.0001 pip value)
    pip_factor = 0.0001
    risk_pips = risk_amount / pip_factor
    reward_pips = reward_amount / pip_factor
    
    print(f"Risk Pips: {risk_pips:.1f}")
    print(f"Reward Pips: {reward_pips:.1f}")
    
    # Calculate RR ratio
    if risk_pips > 0:
        rr_ratio = reward_pips / risk_pips
        print(f"RR Ratio: {reward_pips:.1f} / {risk_pips:.1f} = {rr_ratio:.2f}")
        print(f"Expected Display: 1:{rr_ratio:.1f}")
    else:
        print("❌ ERROR: Risk pips is zero or negative!")
    
    print()
    print("🎯 EXPECTED vs ACTUAL:")
    print(f"Expected RR: 1:{rr_ratio:.1f}")
    print(f"Actual RR from user: 1:0.0")
    print()
    
    # Test minimum RR requirement
    min_rr = 2.0
    print(f"📋 RR Quality Check:")
    if rr_ratio >= min_rr:
        print(f"✅ RR {rr_ratio:.1f} meets minimum requirement of {min_rr}")
    else:
        print(f"❌ RR {rr_ratio:.1f} below minimum requirement of {min_rr}")
        print(f"🔧 Signal should be rejected or TP adjusted")
    
    return rr_ratio

def test_day_generator_rr():
    """Test the actual DAY generator RR calculation"""
    print("\n" + "="*55)
    print("🧪 TESTING DAY GENERATOR RR CALCULATION")
    print("="*55)
    
    try:
        config = Settings()
        detector = DayPatternDetector()
        
        # Create a test signal with problematic values
        test_signal = detector._create_signal_dict(
            symbol='EURUSD=X',
            direction='SHORT',
            entry=1.17440,
            stop_loss=1.17493,
            take_profit=1.17307,
            pattern='test_short',
            confluence_factors=['test'],
            reasoning='Test SHORT signal with RR issue'
        )
        
        if test_signal:
            print("✅ Signal Created Successfully")
            print(f"Symbol: {test_signal['symbol']}")
            print(f"Direction: {test_signal['direction']}")
            print(f"Entry: {test_signal['entry_price']:.5f}")
            print(f"SL: {test_signal['stop_loss']:.5f}")
            print(f"TP: {test_signal['take_profit']:.5f}")
            print(f"SL Pips: {test_signal.get('sl_pips', 'N/A')}")
            print(f"TP Pips: {test_signal.get('tp_pips', 'N/A')}")
            print(f"RR Ratio: {test_signal.get('rr_ratio', 'N/A')}")
            print(f"Risk Reward: {test_signal.get('risk_reward', 'N/A')}")
        else:
            print("❌ Signal creation failed - likely due to RR validation")
            
    except Exception as e:
        print(f"❌ Error testing DAY generator: {e}")
        import traceback
        traceback.print_exc()

def test_minimum_rr_enforcement():
    """Test minimum RR enforcement"""
    print("\n" + "="*55)
    print("🛡️ TESTING MINIMUM RR ENFORCEMENT")
    print("="*55)
    
    config = Settings()
    detector = DayPatternDetector()
    
    test_cases = [
        # Case 1: Good RR (should pass)
        {
            'name': 'Good RR (2.5:1)',
            'entry': 1.1000,
            'sl': 1.0980,      # 20 pips risk
            'tp': 1.1050,      # 50 pips reward = 2.5R
            'should_pass': True
        },
        # Case 2: Poor RR (should fail)
        {
            'name': 'Poor RR (1:1)',
            'entry': 1.1000,
            'sl': 1.0980,      # 20 pips risk
            'tp': 1.1020,      # 20 pips reward = 1R
            'should_pass': False
        },
        # Case 3: User's problematic signal
        {
            'name': "User's Signal",
            'entry': 1.17440,
            'sl': 1.17493,
            'tp': 1.17307,
            'should_pass': True  # Should pass after fix
        }
    ]
    
    for case in test_cases:
        print(f"\n📋 Testing: {case['name']}")
        
        signal = detector._create_signal_dict(
            symbol='EURUSD=X',
            direction='SHORT',
            entry=case['entry'],
            stop_loss=case['sl'],
            take_profit=case['tp'],
            pattern='test',
            confluence_factors=['test'],
            reasoning='Test signal'
        )
        
        if signal:
            rr = signal.get('rr_ratio', 0)
            print(f"  ✅ Signal created - RR: 1:{rr:.1f}")
        else:
            print(f"  ❌ Signal rejected (likely poor RR)")
        
        # Check expectation
        if case['should_pass'] and signal:
            print(f"  ✅ Expected: PASS, Actual: PASS")
        elif not case['should_pass'] and not signal:
            print(f"  ✅ Expected: FAIL, Actual: FAIL")
        else:
            print(f"  ⚠️  Unexpected result!")

if __name__ == "__main__":
    manual_rr = test_rr_calculation()
    test_day_generator_rr()
    test_minimum_rr_enforcement()
    
    print("\n" + "🔧 FIX SUMMARY")
    print("="*55)
    print("Issues Found:")
    print("1. RR calculation returning 0.0 instead of correct value")
    print("2. Need to enforce minimum 2:1 RR ratio")
    print("3. Signal validation may be failing silently")
    print()
    print("Next Steps:")
    print("1. Fix RR calculation logic in DAY generator")
    print("2. Add minimum RR validation")
    print("3. Improve error reporting for rejected signals")