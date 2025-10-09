"""
Updated ML prediction system for scalp-optimized models.
"""

import pandas as pd
import numpy as np
import joblib
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)

class ScalpMLPredictor:
    """ML predictor optimized for scalping models."""
    
    def __init__(self):
        self.models_dir = Path("models")
        self.current_model = None
        self.current_calibrator = None
        self.feature_config = None
        self.model_version = None
        
        # Load latest scalp model
        self._load_latest_model()
    
    def _load_latest_model(self):
        """Load the latest scalp model."""
        if not self.models_dir.exists():
            logger.warning("Models directory not found")
            return
        
        # Find latest scalp model
        model_files = list(self.models_dir.glob("scalp_model_*_model.pkl"))
        
        if not model_files:
            logger.warning("No scalp models found")
            return
        
        # Sort by timestamp and get latest
        latest_model = sorted(model_files, key=lambda x: x.name)[-1]
        # Extract version properly - the file is scalp_model_TIMESTAMP_model.pkl
        # We want: scalp_model_TIMESTAMP (remove the final _model only)
        full_name = latest_model.stem  # removes .pkl: scalp_model_20251009_100538_model
        if full_name.endswith("_model"):
            model_version = full_name[:-6]  # Remove last 6 characters "_model"
        else:
            model_version = full_name
        
        logger.info(f"Latest model file: {latest_model.name}")
        logger.info(f"File stem: {full_name}")
        logger.info(f"Extracted version: {model_version}")
        logger.info(f"Expected full filename: {model_version}_model.pkl")
        
        try:
            # Load model components - construct paths properly for Windows
            model_path = Path(self.models_dir) / f"{model_version}_model.pkl"
            calibrator_path = Path(self.models_dir) / f"{model_version}_calibrator.pkl"
            config_path = Path(self.models_dir) / f"{model_version}_config.json"
            
            logger.info(f"Looking for model at: {model_path}")
            logger.info(f"Model path exists: {model_path.exists()}")
            
            self.current_model = joblib.load(model_path)
            self.current_calibrator = joblib.load(calibrator_path)
            
            with open(config_path, 'r') as f:
                self.feature_config = json.load(f)
            
            self.model_version = model_version
            
            logger.info(f"✅ Loaded scalp model: {model_version}")
            logger.info(f"📊 Model accuracy: {self.feature_config.get('cv_accuracy', 0):.3f}")
            
        except Exception as e:
            logger.error(f"Failed to load model {model_version}: {e}")
    
    def extract_features_for_prediction(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract the same features used during training."""
        if df is None or len(df) < 20:
            return pd.DataFrame()
        
        features = pd.DataFrame(index=df.index)
        
        # Price-based features (short-term)
        features['returns_1'] = df['close'].pct_change(1)
        features['returns_3'] = df['close'].pct_change(3) 
        features['returns_6'] = df['close'].pct_change(6)
        
        # Volatility features
        features['volatility_6'] = df['close'].rolling(6).std()
        features['volatility_12'] = df['close'].rolling(12).std()
        
        # Volume features
        features['volume_ratio'] = df['volume'] / df['volume'].rolling(12).mean()
        features['volume_spike'] = (df['volume'] > df['volume'].rolling(12).mean() * 1.5).astype(int)
        
        # Range features
        features['true_range'] = np.maximum(
            df['high'] - df['low'],
            np.maximum(
                np.abs(df['high'] - df['close'].shift()),
                np.abs(df['low'] - df['close'].shift())
            )
        )
        features['atr_6'] = features['true_range'].rolling(6).mean()
        features['range_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
        
        # Momentum features (scalp-friendly)
        features['rsi_6'] = self._calculate_rsi(df['close'], 6)
        features['rsi_12'] = self._calculate_rsi(df['close'], 12)
        
        # Moving averages (short-term)
        features['sma_6'] = df['close'].rolling(6).mean()
        features['sma_12'] = df['close'].rolling(12).mean()
        features['price_vs_sma6'] = (df['close'] - features['sma_6']) / features['sma_6']
        features['price_vs_sma12'] = (df['close'] - features['sma_12']) / features['sma_12']
        
        # Scalp patterns
        features['hammer'] = self._detect_hammer(df)
        features['doji'] = self._detect_doji(df)
        features['engulfing'] = self._detect_engulfing(df)
        
        # Session time (scalping is session-dependent)
        features['hour'] = pd.to_datetime(df.index).hour
        features['london_session'] = ((features['hour'] >= 8) & (features['hour'] <= 16)).astype(int)
        features['ny_session'] = ((features['hour'] >= 13) & (features['hour'] <= 21)).astype(int)
        features['overlap_session'] = ((features['hour'] >= 13) & (features['hour'] <= 16)).astype(int)
        
        # Fill any NaN values
        features = features.fillna(0)
        
        return features
    
    def _calculate_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """Calculate RSI indicator."""
        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _detect_hammer(self, df: pd.DataFrame) -> pd.Series:
        """Detect hammer candle patterns."""
        body = np.abs(df['close'] - df['open'])
        lower_shadow = np.minimum(df['open'], df['close']) - df['low']
        upper_shadow = df['high'] - np.maximum(df['open'], df['close'])
        
        return (
            (lower_shadow > 2 * body) & 
            (upper_shadow < 0.5 * body) &
            (body > 0.1 * (df['high'] - df['low']))
        ).astype(int)
    
    def _detect_doji(self, df: pd.DataFrame) -> pd.Series:
        """Detect doji candle patterns."""
        body = np.abs(df['close'] - df['open'])
        total_range = df['high'] - df['low']
        
        return (body < 0.1 * total_range).astype(int)
    
    def _detect_engulfing(self, df: pd.DataFrame) -> pd.Series:
        """Detect engulfing patterns."""
        body_curr = np.abs(df['close'] - df['open'])
        body_prev = np.abs(df['close'].shift() - df['open'].shift())
        
        bullish_engulf = (
            (df['close'] > df['open']) &  # Current bullish
            (df['close'].shift() < df['open'].shift()) &  # Previous bearish
            (df['close'] > df['open'].shift()) &  # Close above prev open
            (df['open'] < df['close'].shift()) &  # Open below prev close
            (body_curr > body_prev)  # Larger body
        )
        
        bearish_engulf = (
            (df['close'] < df['open']) &  # Current bearish
            (df['close'].shift() > df['open'].shift()) &  # Previous bullish
            (df['close'] < df['open'].shift()) &  # Close below prev open
            (df['open'] > df['close'].shift()) &  # Open above prev close
            (body_curr > body_prev)  # Larger body
        )
        
        return (bullish_engulf | bearish_engulf).astype(int)
    
    def predict_scalp_signals(self, df: pd.DataFrame, symbol: str, min_confidence: float = 0.70) -> List[Dict]:
        """Generate enhanced scalp signal predictions with quality awareness."""
        if self.current_model is None:
            logger.warning("No scalp model loaded")
            return []
        
        if df is None or len(df) < 20:
            logger.warning(f"Insufficient data for {symbol}")
            return []
        
        # Extract features
        features = self.extract_features_for_prediction(df)
        
        if features.empty:
            logger.warning(f"No features extracted for {symbol}")
            return []
        
        # Get the latest bar for prediction
        latest_features = features.iloc[-1:].fillna(0)
        
        # Ensure feature alignment
        expected_features = self.feature_config['feature_columns']
        
        # Reorder features to match training order
        try:
            latest_features = latest_features[expected_features]
        except KeyError as e:
            logger.error(f"Feature mismatch for {symbol}: {e}")
            return []
        
        # Generate prediction
        try:
            # Raw prediction
            raw_prob = self.current_model.predict_proba(latest_features)[0, 1]
            
            # Calibrated prediction
            calibrated_prob = self.current_calibrator.predict_proba(latest_features)[0, 1]
            
            # Binary prediction
            binary_pred = self.current_calibrator.predict(latest_features)[0]
            
            confidence = calibrated_prob * 100  # Convert to percentage
            
            # Enhanced confidence threshold for quality
            if confidence < min_confidence * 100:
                return []
            
            # Create signal with enhanced information
            current_price = df.iloc[-1]['close']
            
            # Determine direction based on enhanced analysis
            direction = self._determine_optimal_direction(df, confidence)
            
            # Enhanced target calculation
            signal = self._create_enhanced_signal(symbol, current_price, direction, confidence, df)
            
            logger.info(f"🎯 Enhanced scalp signal: {symbol} {direction} @ {confidence:.1f}% confidence")
            
            return [signal]
            
        except Exception as e:
            logger.error(f"Prediction error for {symbol}: {e}")
            return []
    
    def _determine_optimal_direction(self, df: pd.DataFrame, confidence: float) -> str:
        """Determine optimal direction based on enhanced market analysis."""
        try:
            # Multi-factor direction analysis
            recent_bars = df.tail(5)
            
            # 1. Recent momentum
            momentum_score = recent_bars['close'].pct_change().sum()
            
            # 2. Volume analysis  
            avg_volume = df['volume'].rolling(20).mean().iloc[-1]
            recent_volume = recent_bars['volume'].mean()
            volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1
            
            # 3. Price position in recent range
            recent_high = recent_bars['high'].max()
            recent_low = recent_bars['low'].min()
            current_price = df.iloc[-1]['close']
            price_position = (current_price - recent_low) / (recent_high - recent_low) if recent_high > recent_low else 0.5
            
            # 4. Enhanced direction scoring
            bullish_factors = 0
            bearish_factors = 0
            
            if momentum_score > 0.001:  # Positive momentum
                bullish_factors += 1
            elif momentum_score < -0.001:  # Negative momentum
                bearish_factors += 1
            
            if volume_ratio > 1.2:  # Higher volume
                if momentum_score > 0:
                    bullish_factors += 1
                else:
                    bearish_factors += 1
            
            if price_position < 0.3:  # Near recent low
                bullish_factors += 1
            elif price_position > 0.7:  # Near recent high
                bearish_factors += 1
            
            # Confidence-weighted decision
            if confidence > 80:
                # High confidence - use stronger bias
                return "LONG" if bullish_factors >= bearish_factors else "SHORT"
            else:
                # Medium confidence - be more conservative
                if bullish_factors > bearish_factors + 1:
                    return "LONG"
                elif bearish_factors > bullish_factors + 1:
                    return "SHORT"
                else:
                    # Default to recent momentum direction
                    return "LONG" if momentum_score > 0 else "SHORT"
                    
        except Exception as e:
            logger.error(f"Error determining direction: {e}")
            return "LONG"  # Default fallback
    
    def _create_enhanced_signal(self, symbol: str, current_price: float, direction: str, 
                               confidence: float, df: pd.DataFrame) -> Dict:
        """Create enhanced signal with improved risk management."""
        try:
            pip_value = 0.0001 if 'JPY' not in symbol else 0.01
            
            # Enhanced SL/TP calculation based on ATR and market conditions
            atr = self._calculate_signal_atr(df)
            volatility_ratio = self._get_volatility_ratio(df)
            
            # Dynamic SL based on market conditions
            base_sl_pips = 10
            if volatility_ratio > 1.5:  # High volatility
                sl_pips = min(15, base_sl_pips * 1.3)
            elif volatility_ratio < 0.8:  # Low volatility
                sl_pips = max(8, base_sl_pips * 0.8)
            else:
                sl_pips = base_sl_pips
            
            # Enhanced TP based on confidence and market structure
            if confidence > 85:
                tp_ratio = 2.5  # Higher target for high confidence
            elif confidence > 75:
                tp_ratio = 2.2
            else:
                tp_ratio = 2.0
            
            tp_pips = sl_pips * tp_ratio
            
            # Calculate precise levels
            if direction == "LONG":
                entry_price = current_price
                stop_loss = entry_price - (sl_pips * pip_value)
                take_profit = entry_price + (tp_pips * pip_value)
            else:
                entry_price = current_price
                stop_loss = entry_price + (sl_pips * pip_value)
                take_profit = entry_price - (tp_pips * pip_value)
            
            # Create enhanced signal
            signal = {
                'symbol': symbol,
                'direction': direction,
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'sl_pips': round(sl_pips, 1),
                'tp_pips': round(tp_pips, 1),
                'confidence': confidence,
                'raw_probability': self.current_model.predict_proba([[0]*len(self.feature_config['feature_columns'])])[0, 1] * 100,
                'calibrated_probability': confidence,
                'binary_prediction': 1 if confidence > 50 else 0,
                'model_version': self.model_version,
                'signal_type': 'SCALP',
                'timeframe': '5m',
                'risk_reward': round(tp_ratio, 1),
                'entry_reason': 'Enhanced_ML_Scalp_Signal',
                'atr_based': True,
                'volatility_ratio': round(volatility_ratio, 2),
                'timestamp': datetime.now().isoformat(),
                'session': self._get_current_session(),
                'market_condition': self._assess_market_condition(df),
                'entry_type_hint': 'Limit order preferred at POI'
            }
            
            return signal
            
        except Exception as e:
            logger.error(f"Error creating enhanced signal: {e}")
            return {}
    
    def _calculate_signal_atr(self, df: pd.DataFrame) -> float:
        """Calculate ATR for signal generation."""
        try:
            if len(df) < 14:
                return df['close'].iloc[-1] * 0.002
            
            high = df['high']
            low = df['low']
            close = df['close']
            
            tr1 = high - low
            tr2 = np.abs(high - close.shift())
            tr3 = np.abs(low - close.shift())
            
            true_range = np.maximum(tr1, np.maximum(tr2, tr3))
            atr = true_range.rolling(14).mean().iloc[-1]
            
            return atr if not pd.isna(atr) else df['close'].iloc[-1] * 0.002
            
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}")
            return df['close'].iloc[-1] * 0.002
    
    def _get_volatility_ratio(self, df: pd.DataFrame) -> float:
        """Get current volatility ratio vs recent average."""
        try:
            if len(df) < 20:
                return 1.0
            
            current_vol = df['close'].rolling(5).std().iloc[-1]
            avg_vol = df['close'].rolling(20).std().mean()
            
            if avg_vol == 0:
                return 1.0
            
            return current_vol / avg_vol
            
        except Exception as e:
            logger.error(f"Error calculating volatility ratio: {e}")
            return 1.0
    
    def _get_current_session(self) -> str:
        """Get current trading session."""
        try:
            now = datetime.now(pytz.timezone('Europe/London'))
            hour = now.hour
            
            if 8 <= hour <= 16:
                return "London"
            elif 13 <= hour <= 21:
                return "NewYork"
            elif 22 <= hour or hour <= 6:
                return "Asian"
            else:
                return "Transition"
                
        except Exception as e:
            logger.error(f"Error getting session: {e}")
            return "Unknown"
    
    def _assess_market_condition(self, df: pd.DataFrame) -> str:
        """Assess current market condition."""
        try:
            if len(df) < 20:
                return "Unknown"
            
            # Trend assessment
            sma_10 = df['close'].rolling(10).mean()
            sma_20 = df['close'].rolling(20).mean()
            
            current_price = df['close'].iloc[-1]
            sma_10_val = sma_10.iloc[-1]
            sma_20_val = sma_20.iloc[-1]
            
            # Volatility assessment
            vol_ratio = self._get_volatility_ratio(df)
            
            if current_price > sma_10_val > sma_20_val:
                trend = "Uptrend"
            elif current_price < sma_10_val < sma_20_val:
                trend = "Downtrend"
            else:
                trend = "Sideways"
            
            if vol_ratio > 1.3:
                volatility = "High"
            elif vol_ratio < 0.7:
                volatility = "Low"
            else:
                volatility = "Normal"
            
            return f"{trend}_{volatility}Vol"
            
        except Exception as e:
            logger.error(f"Error assessing market condition: {e}")
            return "Unknown"
    
    def get_model_info(self) -> Dict:
        """Get current model information."""
        if self.feature_config is None:
            return {"status": "No model loaded"}
        
        return {
            "status": "Model loaded",
            "version": self.model_version,
            "accuracy": self.feature_config.get('cv_accuracy', 0),
            "success_rate": self.feature_config.get('success_rate', 0),
            "training_samples": self.feature_config.get('training_samples', 0),
            "timeframe": self.feature_config.get('timeframe', '5m'),
            "model_type": self.feature_config.get('model_type', 'Unknown')
        }


# Global predictor instance
_scalp_predictor = None

def get_scalp_predictor() -> ScalpMLPredictor:
    """Get global scalp predictor instance."""
    global _scalp_predictor
    if _scalp_predictor is None:
        _scalp_predictor = ScalpMLPredictor()
    return _scalp_predictor


def predict_scalp_signals(df: pd.DataFrame, symbol: str, min_confidence: float = 0.65) -> List[Dict]:
    """Convenience function for scalp signal prediction."""
    predictor = get_scalp_predictor()
    return predictor.predict_scalp_signals(df, symbol, min_confidence)


if __name__ == "__main__":
    # Test the predictor
    predictor = ScalpMLPredictor()
    info = predictor.get_model_info()
    print("🧠 Scalp ML Model Info:")
    for key, value in info.items():
        print(f"   {key}: {value}")