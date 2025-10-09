#!/usr/bin/env python3
"""Test oil pip calculation for DAY trading signals"""

from smc_signals.day.patterns import DayPatternDetector

def test_oil_pip_calculation():
    """Test that oil pip calculations are working correctly"""
    print("🛢️ Testing Oil Pip Calculation")
    print("=" * 40)
    
    detector = DayPatternDetector()
    
    # Test Brent Oil signal
    oil_signal = detector._create_signal_dict(
        symbol='BZ=F',
        direction='LONG',
        entry=70.00,
        stop_loss=68.50,   # $1.50 risk
        take_profit=73.00, # $3.00 reward (2R)
        pattern='test_oil',
        confluence_factors=['test'],
        reasoning='Test oil signal'
    )
    
    if oil_signal:
        print(f"✅ Oil Signal Created Successfully")
        print(f"Entry: ${oil_signal['entry_price']:.2f}")
        print(f"Stop Loss: ${oil_signal['stop_loss']:.2f}")
        print(f"Take Profit: ${oil_signal['take_profit']:.2f}")
        print(f"Risk: ${oil_signal['entry_price'] - oil_signal['stop_loss']:.2f}")
        print(f"Reward: ${oil_signal['take_profit'] - oil_signal['entry_price']:.2f}")
        print(f"R:R Ratio: {oil_signal['risk_reward']:.1f}")
        print(f"SL Pips: {oil_signal['sl_pips']:.1f} (should be 1.5)")
        print(f"TP Pips: {oil_signal['tp_pips']:.1f} (should be 3.0)")
    else:
        print("❌ Failed to create oil signal")
    
    print("\n" + "=" * 40)
    
    # Test comparison with forex
    forex_signal = detector._create_signal_dict(
        symbol='EURUSD=X',
        direction='LONG',
        entry=1.1000,
        stop_loss=1.0950,   # 50 pips risk
        take_profit=1.1100, # 100 pips reward (2R)
        pattern='test_forex',
        confluence_factors=['test'],
        reasoning='Test forex signal'
    )
    
    if forex_signal:
        print(f"📊 Forex Comparison (EURUSD)")
        print(f"SL Pips: {forex_signal['sl_pips']:.1f} (should be 50.0)")
        print(f"TP Pips: {forex_signal['tp_pips']:.1f} (should be 100.0)")
        print(f"R:R Ratio: {forex_signal['risk_reward']:.1f}")

if __name__ == "__main__":
    test_oil_pip_calculation()