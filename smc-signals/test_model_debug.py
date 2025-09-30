#!/usr/bin/env python3
"""Test model loading and prediction pipeline."""

import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, '.')

def test_model_loading():
    """Test if models can be loaded."""
    try:
        from smc_signals.ml.train import get_latest_model_version, load_model_artifacts
        
        print("=== Model Loading Test ===")
        
        # Check latest version
        latest_version = get_latest_model_version()
        print(f"Latest model version: {latest_version}")
        
        if latest_version:
            # Try to load the model
            model, calibrator, feature_config = load_model_artifacts(latest_version)
            print("✅ Model loaded successfully!")
            print(f"Model type: {type(model)}")
            print(f"Calibrator type: {type(calibrator)}")
            print(f"Features expected: {len(feature_config.get('feature_columns', []))}")
            print(f"Feature columns: {feature_config.get('feature_columns', [])}")
            
            return True, latest_version, feature_config
        else:
            print("❌ No model version found")
            return False, None, None
            
    except Exception as e:
        print(f"❌ Model loading failed: {e}")
        import traceback
        traceback.print_exc()
        return False, None, None

def test_prediction_pipeline():
    """Test the prediction pipeline with mock data."""
    try:
        from smc_signals.ml.predict import predict_setups
        from smc_signals.smc.compose import SmcSetup
        import pandas as pd
        
        print("\n=== Prediction Pipeline Test ===")
        
        # Create mock setup with enhanced fields
        mock_setup = SmcSetup(
            index=100,
            symbol='EURUSD_X',
            direction='LONG',
            setup_type='Mock Setup',
            entry_price=1.1000,
            stop_loss=1.0970,
            take_profit=1.1060,
            risk_reward=2.0,
            sl_pips=30.0,
            tp_pips=60.0,
            breakeven_win_rate=0.33,
            risk_percentage=0.27,
            reward_percentage=0.54,
            entry_reason="Mock entry",
            sl_reason="30 pip SL",
            tp_reason="60 pip TP",
            bos_events=[],
            choch_events=[],
            order_blocks=[],
            liquidity_sweeps=[],
            fair_value_gaps=[],
            points_of_interest=[],
            confluence_score=65.0,
            setup_strength=0.7,
            session='London',
            round_number_proximity=0.5,
            market_structure='Bullish'
        )
        
        # Create mock features
        features = pd.DataFrame([{
            'returns': 0.001,
            'volume': 1000,
            'volatility': 0.01,
            'sma_20': 1.1000,
            'rsi': 55.0
        }])
        
        # Test prediction
        predictions = predict_setups([mock_setup], features)
        
        if predictions:
            pred = predictions[0]
            print("✅ Prediction successful!")
            print(f"Confidence: {pred['confidence']:.2f}%")
            print(f"SL Pips: {pred.get('sl_pips', 'Missing')}")
            print(f"TP Pips: {pred.get('tp_pips', 'Missing')}")
            print(f"Risk Reward: {pred.get('risk_reward', 'Missing')}")
            return True
        else:
            print("❌ No predictions generated")
            return False
            
    except Exception as e:
        print(f"❌ Prediction failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Test model loading
    model_ok, version, config = test_model_loading()
    
    # Test prediction pipeline
    if model_ok:
        prediction_ok = test_prediction_pipeline()
        
        if prediction_ok:
            print("\n🎉 All tests passed! The issue might be elsewhere.")
        else:
            print("\n⚠️ Prediction pipeline has issues")
    else:
        print("\n⚠️ Model loading has issues - this explains the 70% confidence fallback")