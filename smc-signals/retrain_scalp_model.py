"""
Scalp-Specific ML Model Training Configuration
Optimized for 1-5 minute scalping trades with quick resolution.
"""

from smc_signals.config import get_settings
from smc_signals.ml.train import train_model, save_model_artifacts
from smc_signals.features.featurize import make_features
from smc_signals.features.targets import make_labels
from smc_signals.data.fetch import load_ohlcv
from smc_signals.smc.compose import SmcSetup
from smc_signals.utils.logging import get_logger
import pandas as pd
from datetime import datetime
from pathlib import Path

logger = get_logger(__name__)

class ScalpMLTrainer:
    """Specialized ML trainer for scalping strategies."""
    
    def __init__(self):
        self.settings = get_settings()
        
        # Override settings for scalping
        self.scalp_config = {
            "timeframe": "5m",          # 5-minute bars for scalping
            "horizon_bars": 6,          # 6 bars = 30 minutes max trade duration
            "lookback_days": 30,        # Less historical data needed for scalping
            "min_sl_pips": 5,           # Tighter stops for scalping
            "max_sl_pips": 15,          # Maximum 15 pips SL
            "min_tp_pips": 8,           # Quick profit targets
            "max_tp_pips": 25,          # Maximum 25 pips TP
            "symbols": [                # Scalping-friendly pairs
                "EURUSD=X", "GBPUSD=X", "USDJPY=X", 
                "USDCHF=X", "AUDUSD=X", "USDCAD=X", "NZDUSD=X"
            ]
        }
    
    def collect_scalp_training_data(self):
        """Collect training data optimized for scalping."""
        logger.info("🔄 Collecting scalp training data...")
        
        all_setups = []
        all_dataframes = {}
        
        for symbol in self.scalp_config["symbols"]:
            try:
                logger.info(f"Loading scalp data for {symbol}")
                
                # Load 5-minute data for scalping
                df = load_ohlcv(
                    symbol, 
                    interval='5m', 
                    lookback_days=self.scalp_config["lookback_days"]
                )
                
                if df is None or len(df) < 100:
                    logger.warning(f"Insufficient data for {symbol}")
                    continue
                
                # Generate scalp setups (mock for now - you'd use real SMC detection)
                setups = self._generate_scalp_setups(df, symbol)
                
                all_setups.extend(setups)
                all_dataframes[symbol] = df
                
                logger.info(f"Generated {len(setups)} scalp setups for {symbol}")
                
            except Exception as e:
                logger.error(f"Error loading data for {symbol}: {e}")
                continue
        
        return all_setups, all_dataframes
    
    def _generate_scalp_setups(self, df: pd.DataFrame, symbol: str):
        """Generate scalp-specific setups with tight SL/TP."""
        setups = []
        
        # Simple scalp setup detection (you'd replace with real SMC logic)
        for i in range(50, len(df) - self.scalp_config["horizon_bars"]):
            current_bar = df.iloc[i]
            
            # Mock scalp setup conditions
            if i % 10 == 0:  # Every 10th bar for demo
                
                # LONG setup
                entry_price = current_bar["close"]
                sl_pips = 10  # Tight 10-pip stop for scalping
                tp_pips = 15  # Quick 15-pip target
                
                # Convert pips to price levels
                pip_value = 0.0001 if "JPY" not in symbol else 0.01
                stop_loss = entry_price - (sl_pips * pip_value)
                take_profit = entry_price + (tp_pips * pip_value)
                
                setup = SmcSetup(
                    index=i,
                    symbol=symbol,
                    direction="LONG",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    sl_pips=sl_pips,
                    tp_pips=tp_pips,
                    risk_reward=tp_pips / sl_pips,
                    entry_reason="Scalp_Long_Setup",
                    sl_reason="Scalp_Tight_SL",
                    tp_reason="Scalp_Quick_TP",
                    setup_type="SCALP",
                    confluence_score=0.7,
                    setup_strength="MEDIUM",
                    session="London",
                    market_structure="BULLISH"
                )
                
                setups.append(setup)
        
        return setups
    
    def train_scalp_model(self):
        """Train ML model specifically for scalping."""
        logger.info("🚀 Starting scalp-optimized ML training...")
        
        # Collect training data
        setups, dataframes = self.collect_scalp_training_data()
        
        if not setups:
            logger.error("No training setups found!")
            return None
        
        logger.info(f"Total scalp setups for training: {len(setups)}")
        
        # Generate features
        logger.info("🔧 Generating scalp features...")
        # For demo purposes, create basic features
        features_data = []
        labels_data = []
        
        for setup in setups:
            symbol_df = dataframes[setup.symbol]
            
            # Generate scalp-specific features
            features = self._extract_scalp_features(symbol_df, setup)
            label = self._evaluate_scalp_outcome(symbol_df, setup)
            
            features_data.append(features)
            labels_data.append(label)
        
        # Convert to DataFrame
        X = pd.DataFrame(features_data)
        y = labels_data
        
        logger.info(f"Training features shape: {X.shape}")
        logger.info(f"Training labels: {len(y)} (Success rate: {sum(y)/len(y):.2%})")
        
        # Train model with scalp-optimized parameters
        model, calibrator, training_info = train_model(
            X, y,
            validation_split=0.2,
            hyperparameter_tuning=True
        )
        
        # Save scalp-specific model
        version = save_model_artifacts(
            model=model,
            calibrator=calibrator,
            training_info=training_info,
            feature_columns=list(X.columns),
            symbols=self.scalp_config["symbols"],
            timeframe="5m"
        )
        
        logger.info(f"✅ Scalp model trained and saved: {version}")
        return version
    
    def _extract_scalp_features(self, df: pd.DataFrame, setup: SmcSetup):
        """Extract features optimized for scalping."""
        idx = setup.index
        
        # Scalp-specific features (short-term focused)
        features = {
            "scalp_momentum_5": df.iloc[idx-5:idx]["close"].pct_change().mean(),
            "scalp_volatility_5": df.iloc[idx-5:idx]["close"].pct_change().std(),
            "scalp_volume_ratio": df.iloc[idx]["volume"] / df.iloc[idx-5:idx]["volume"].mean(),
            "scalp_range_ratio": (df.iloc[idx]["high"] - df.iloc[idx]["low"]) / df.iloc[idx]["close"],
            "scalp_close_position": (df.iloc[idx]["close"] - df.iloc[idx]["low"]) / (df.iloc[idx]["high"] - df.iloc[idx]["low"]),
            "scalp_rsi_5": 50,  # Mock RSI for demo
            "scalp_sma_cross": df.iloc[idx]["close"] - df.iloc[idx-5:idx]["close"].mean(),
            "scalp_pip_sl": setup.sl_pips,
            "scalp_pip_tp": setup.tp_pips,
            "scalp_risk_reward": setup.risk_reward
        }
        
        return features
    
    def _evaluate_scalp_outcome(self, df: pd.DataFrame, setup: SmcSetup):
        """Evaluate scalp trade outcome within short timeframe."""
        start_idx = setup.index
        end_idx = min(len(df), start_idx + self.scalp_config["horizon_bars"])
        
        future_bars = df.iloc[start_idx + 1:end_idx]
        
        if len(future_bars) == 0:
            return 0
        
        # Check if TP hit before SL within 30 minutes
        for _, bar in future_bars.iterrows():
            if setup.direction == "LONG":
                if bar["high"] >= setup.take_profit:
                    return 1  # Success
                if bar["low"] <= setup.stop_loss:
                    return 0  # Failure
            else:  # SHORT
                if bar["low"] <= setup.take_profit:
                    return 1  # Success
                if bar["high"] >= setup.stop_loss:
                    return 0  # Failure
        
        return 0  # No resolution within timeframe


def retrain_scalp_model():
    """Main function to retrain scalp-optimized ML model."""
    trainer = ScalpMLTrainer()
    version = trainer.train_scalp_model()
    
    if version:
        print(f"✅ Scalp ML model retrained successfully: {version}")
        print("🎯 Model optimized for:")
        print("   • 5-minute timeframe")
        print("   • 30-minute max trade duration")
        print("   • 5-15 pip stops")
        print("   • 8-25 pip targets")
        print("   • Quick scalp resolution")
    else:
        print("❌ Failed to retrain scalp model")


if __name__ == "__main__":
    retrain_scalp_model()