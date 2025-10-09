"""
Simplified Scalp ML Model Training
Creates a lightweight model optimized specifically for scalping patterns.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import joblib
from typing import List, Dict, Any

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report, accuracy_score
from sklearn.calibration import CalibratedClassifierCV

from smc_signals.data.fetch import load_ohlcv
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)

class SimpleScalpTrainer:
    """Simplified scalp model trainer using pattern-based features."""
    
    def __init__(self):
        self.symbols = [
            "EURUSD=X", "GBPUSD=X", "USDJPY=X", 
            "USDCHF=X", "AUDUSD=X", "USDCAD=X", "NZDUSD=X"
        ]
        self.models_dir = Path("models")
        self.models_dir.mkdir(exist_ok=True)
    
    def extract_scalp_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract scalping-specific features from 5-minute data."""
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
        features['rsi_6'] = self.calculate_rsi(df['close'], 6)
        features['rsi_12'] = self.calculate_rsi(df['close'], 12)
        
        # Moving averages (short-term)
        features['sma_6'] = df['close'].rolling(6).mean()
        features['sma_12'] = df['close'].rolling(12).mean()
        features['price_vs_sma6'] = (df['close'] - features['sma_6']) / features['sma_6']
        features['price_vs_sma12'] = (df['close'] - features['sma_12']) / features['sma_12']
        
        # Scalp patterns
        features['hammer'] = self.detect_hammer(df)
        features['doji'] = self.detect_doji(df)
        features['engulfing'] = self.detect_engulfing(df)
        
        # Session time (scalping is session-dependent)
        features['hour'] = pd.to_datetime(df.index).hour
        features['london_session'] = ((features['hour'] >= 8) & (features['hour'] <= 16)).astype(int)
        features['ny_session'] = ((features['hour'] >= 13) & (features['hour'] <= 21)).astype(int)
        features['overlap_session'] = ((features['hour'] >= 13) & (features['hour'] <= 16)).astype(int)
        
        # Drop NaN values
        features = features.dropna()
        
        return features
    
    def calculate_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """Calculate RSI indicator."""
        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def detect_hammer(self, df: pd.DataFrame) -> pd.Series:
        """Detect hammer candle patterns."""
        body = np.abs(df['close'] - df['open'])
        lower_shadow = np.minimum(df['open'], df['close']) - df['low']
        upper_shadow = df['high'] - np.maximum(df['open'], df['close'])
        
        return (
            (lower_shadow > 2 * body) & 
            (upper_shadow < 0.5 * body) &
            (body > 0.1 * (df['high'] - df['low']))
        ).astype(int)
    
    def detect_doji(self, df: pd.DataFrame) -> pd.Series:
        """Detect doji candle patterns."""
        body = np.abs(df['close'] - df['open'])
        total_range = df['high'] - df['low']
        
        return (body < 0.1 * total_range).astype(int)
    
    def detect_engulfing(self, df: pd.DataFrame) -> pd.Series:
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
    
    def generate_scalp_labels(self, df: pd.DataFrame, horizon: int = 6) -> pd.Series:
        """Generate scalp trade labels (30-minute horizon)."""
        labels = []
        
        for i in range(len(df) - horizon):
            current_close = df.iloc[i]['close']
            future_bars = df.iloc[i+1:i+1+horizon]
            
            if len(future_bars) < horizon:
                labels.append(0)
                continue
            
            # Define scalp targets (smaller than swing trading)
            sl_pips = 12 * (0.0001 if 'JPY' not in str(df.index[0]) else 0.01)
            tp_pips = 18 * (0.0001 if 'JPY' not in str(df.index[0]) else 0.01)
            
            # Check both directions
            long_tp = current_close + tp_pips
            long_sl = current_close - sl_pips
            short_tp = current_close - tp_pips  
            short_sl = current_close + sl_pips
            
            # Check if any direction hits TP before SL
            long_success = False
            short_success = False
            
            for _, bar in future_bars.iterrows():
                # Check LONG trade
                if bar['high'] >= long_tp:
                    long_success = True
                    break
                elif bar['low'] <= long_sl:
                    break
                
                # Check SHORT trade  
                if bar['low'] <= short_tp:
                    short_success = True
                    break
                elif bar['high'] >= short_sl:
                    break
            
            # Label as 1 if either direction succeeds
            labels.append(1 if (long_success or short_success) else 0)
        
        # Pad remaining with 0s
        labels.extend([0] * horizon)
        
        return pd.Series(labels, index=df.index)
    
    def train_scalp_model(self):
        """Train the scalp-optimized model."""
        logger.info("🚀 Starting simplified scalp model training...")
        
        all_features = []
        all_labels = []
        
        for symbol in self.symbols:
            try:
                logger.info(f"Processing {symbol}...")
                
                # Load 5-minute data
                df = load_ohlcv(symbol, interval='5m', lookback_days=30)
                
                if df is None or len(df) < 100:
                    logger.warning(f"Insufficient data for {symbol}")
                    continue
                
                # Extract features
                features = self.extract_scalp_features(df)
                
                # Generate labels
                labels = self.generate_scalp_labels(df)
                
                # Align features and labels
                common_index = features.index.intersection(labels.index)
                if len(common_index) < 50:
                    logger.warning(f"Too few aligned samples for {symbol}")
                    continue
                
                features_aligned = features.loc[common_index]
                labels_aligned = labels.loc[common_index]
                
                all_features.append(features_aligned)
                all_labels.append(labels_aligned)
                
                logger.info(f"Added {len(common_index)} samples from {symbol}")
                
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
                continue
        
        if not all_features:
            logger.error("No training data collected!")
            return None
        
        # Combine all data
        X = pd.concat(all_features, ignore_index=True)
        y = pd.concat(all_labels, ignore_index=True)
        
        # Remove any remaining NaN values
        mask = ~(X.isnull().any(axis=1) | y.isnull())
        X = X[mask]
        y = y[mask]
        
        logger.info(f"Training data: {len(X)} samples, {len(X.columns)} features")
        logger.info(f"Success rate: {y.mean():.2%}")
        
        if len(X) < 100:
            logger.error("Insufficient training data!")
            return None
        
        # Time series split for validation
        tscv = TimeSeriesSplit(n_splits=3)
        
        # Train Random Forest (more stable than LightGBM for small data)
        model = RandomForestClassifier(
            n_estimators=150,
            max_depth=4,
            min_samples_split=10,
            min_samples_leaf=5,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1
        )
        
        # Cross-validation training
        fold_scores = []
        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
            
            model.fit(X_train, y_train)
            val_pred = model.predict(X_val)
            val_score = accuracy_score(y_val, val_pred)
            fold_scores.append(val_score)
            
            logger.info(f"Fold {fold+1} accuracy: {val_score:.3f}")
        
        # Train final model on all data
        model.fit(X, y)
        
        # Calibrate probabilities
        calibrator = CalibratedClassifierCV(model, method='isotonic', cv=3)
        calibrator.fit(X, y)
        
        # Save model
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_version = f"scalp_model_{timestamp}"
        
        # Save artifacts
        joblib.dump(model, self.models_dir / f"{model_version}_model.pkl")
        joblib.dump(calibrator, self.models_dir / f"{model_version}_calibrator.pkl")
        
        # Save feature names
        feature_config = {
            "feature_columns": list(X.columns),
            "version": model_version,
            "created_at": datetime.now().isoformat(),
            "training_samples": len(X),
            "success_rate": float(y.mean()),
            "cv_accuracy": float(np.mean(fold_scores)),
            "timeframe": "5m",
            "horizon_bars": 6,
            "model_type": "RandomForest_Scalp"
        }
        
        import json
        with open(self.models_dir / f"{model_version}_config.json", "w") as f:
            json.dump(feature_config, f, indent=2)
        
        logger.info(f"✅ Scalp model trained and saved: {model_version}")
        logger.info(f"📊 CV Accuracy: {np.mean(fold_scores):.3f}")
        logger.info(f"📈 Success Rate: {y.mean():.2%}")
        
        return model_version


def main():
    """Main training function."""
    trainer = SimpleScalpTrainer()
    version = trainer.train_scalp_model()
    
    if version:
        print(f"✅ Scalp model retrained successfully!")
        print(f"🔧 Model version: {version}")
        print("🎯 Optimized for:")
        print("   • 5-minute scalping timeframe")
        print("   • 30-minute trade resolution")
        print("   • 12-pip stops, 18-pip targets")
        print("   • Session-aware features")
        print("   • Pattern-based signals")
    else:
        print("❌ Failed to train scalp model")


if __name__ == "__main__":
    main()