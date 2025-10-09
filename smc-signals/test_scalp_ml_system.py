"""
Test the new scalp ML system end-to-end.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from smc_signals.data.fetch import load_ohlcv
from scalp_ml_predictor import get_scalp_predictor

def test_scalp_system():
    """Test the complete scalp ML system."""
    print("🧠 Testing OrderFlowIQ Scalp ML System")
    print("=" * 50)
    
    # Get predictor
    predictor = get_scalp_predictor()
    model_info = predictor.get_model_info()
    
    print("📊 Model Information:")
    for key, value in model_info.items():
        if key == 'accuracy':
            print(f"   {key}: {value:.1%}")
        elif key == 'success_rate':
            print(f"   {key}: {value:.1%}")
        else:
            print(f"   {key}: {value}")
    
    print("\n🔍 Testing Signal Generation:")
    print("-" * 30)
    
    # Test signal generation for a few symbols
    test_symbols = ['EURUSD=X', 'GBPUSD=X']
    
    for symbol in test_symbols:
        print(f"\n📈 Testing {symbol}:")
        
        # Load recent data
        df = load_ohlcv(symbol, interval='5m', lookback_days=2)
        
        if df is None or len(df) < 20:
            print(f"   ❌ Insufficient data for {symbol}")
            continue
        
        print(f"   📊 Loaded {len(df)} bars of 5m data")
        
        # Generate signals
        signals = predictor.predict_scalp_signals(df, symbol, min_confidence=0.60)
        
        if signals:
            signal = signals[0]
            print(f"   🎯 Signal generated!")
            print(f"   📍 Direction: {signal['direction']}")
            print(f"   💰 Entry: {signal['entry_price']:.5f}")
            print(f"   🛑 SL: {signal['stop_loss']:.5f} ({signal['sl_pips']} pips)")
            print(f"   🎯 TP: {signal['take_profit']:.5f} ({signal['tp_pips']} pips)")
            print(f"   🔥 Confidence: {signal['confidence']:.1f}%")
            print(f"   ⚖️ Risk:Reward = 1:{signal['risk_reward']:.1f}")
        else:
            print(f"   📭 No signals above 60% confidence")
    
    print("\n" + "=" * 50)
    print("✅ Scalp ML System Test Complete!")
    print(f"🎯 Model optimized for:")
    print(f"   • 5-minute scalping timeframe")
    print(f"   • 30-minute max trade duration")  
    print(f"   • 12-pip stops, 18-pip targets")
    print(f"   • Session-aware trading")
    print(f"   • Pattern-based ML features")

if __name__ == "__main__":
    test_scalp_system()