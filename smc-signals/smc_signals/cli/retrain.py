"""Command-line tool for model retraining."""

import argparse
from datetime import datetime, timedelta
from pathlib import Path
import sys

import pandas as pd
import joblib
import numpy as np

from smc_signals.config import get_settings

# Get settings instance
settings = get_settings()
from smc_signals.data.fetch import load_ohlcv
from smc_signals.features.featurize import make_features
from smc_signals.features.targets import make_labels
from smc_signals.ml.train import train_model
from smc_signals.storage.database import db
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def main():
    """Main function for retraining CLI."""
    parser = argparse.ArgumentParser(description="Retrain SMC signals model")
    
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=settings.symbols,
        help="Symbols to train on"
    )
    parser.add_argument(
        "--lookback-days",
        type=int,
        default=settings.data_lookback_days,
        help="Days of historical data to use"
    )
    parser.add_argument(
        "--model-type",
        choices=["lightgbm", "xgboost"],
        default="lightgbm",
        help="Model type to train"
    )
    parser.add_argument(
        "--n-trials",
        type=int,
        default=50,
        help="Number of hyperparameter optimization trials"
    )
    parser.add_argument(
        "--test-size",
        type=float,
        default=0.2,
        help="Test set size (0.0 to 1.0)"
    )
    parser.add_argument(
        "--min-samples",
        type=int,
        default=100,
        help="Minimum samples required for training"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force retraining even if recent model exists"
    )
    parser.add_argument(
        "--notes",
        type=str,
        help="Notes for this training run"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=settings.models_path,
        help="Output directory for models"
    )
    
    args = parser.parse_args()
    
    try:
        retrain_model(
            symbols=args.symbols,
            lookback_days=args.lookback_days,
            model_type=args.model_type,
            n_trials=args.n_trials,
            test_size=args.test_size,
            min_samples=args.min_samples,
            force=args.force,
            notes=args.notes,
            output_dir=args.output_dir
        )
    except Exception as e:
        logger.error(f"Retraining failed: {e}")
        sys.exit(1)


def retrain_model(
    symbols: list[str],
    lookback_days: int = 365,
    model_type: str = "lightgbm",
    n_trials: int = 50,
    test_size: float = 0.2,
    min_samples: int = 100,
    force: bool = False,
    notes: str | None = None,
    output_dir: Path | None = None
) -> str:
    """Retrain the SMC signals model.
    
    Args:
        symbols: Symbols to train on
        lookback_days: Days of historical data
        model_type: Model type (lightgbm/xgboost)
        n_trials: Hyperparameter optimization trials
        test_size: Test set size
        min_samples: Minimum samples required
        force: Force retraining
        notes: Training run notes
        output_dir: Output directory
        
    Returns:
        Model version string
    """
    logger.info("Starting model retraining")
    
    # Check if recent model exists
    if not force:
        latest_run = db.get_latest_model_run()
        if latest_run:
            last_trained = pd.to_datetime(latest_run["created_at"])
            # Use timezone-naive datetime for consistent comparison
            now = datetime.now()
            time_diff = now - last_trained.to_pydatetime()
            hours_since = time_diff.total_seconds() / 3600
            
            if hours_since < 6:  # Less than 6 hours ago
                logger.warning(f"Model was trained {hours_since:.1f} hours ago. Use --force to retrain.")
                return latest_run["version"]
    
    # Fetch data for all symbols
    logger.info(f"Fetching data for symbols: {symbols}")
    
    all_data = {}
    for symbol in symbols:
        try:
            data = load_ohlcv(
                symbol=symbol,
                lookback_days=lookback_days,
                interval=settings.timeframe
            )
            
            if len(data) < 100:
                logger.warning(f"Insufficient data for {symbol}: {len(data)} bars")
                continue
            
            all_data[symbol] = data
            logger.info(f"Loaded {len(data)} bars for {symbol}")
            
        except Exception as e:
            logger.error(f"Failed to fetch data for {symbol}: {e}")
            continue
    
    if not all_data:
        raise ValueError("No data available for training")
    
    # Create features and labels
    logger.info("Creating features and labels")
    
    features_list = []
    labels_list = []
    
    for symbol, data in all_data.items():
        try:
            # First, we need to detect SMC patterns
            from smc_signals.smc.swings import find_swings
            from smc_signals.smc.bos import detect_bos
            from smc_signals.smc.choch import detect_choch
            from smc_signals.smc.ob import find_order_blocks
            from smc_signals.smc.liquidity import detect_sweeps
            from smc_signals.smc.fvg import find_fvgs
            from smc_signals.smc.poi import rank_pois
            from smc_signals.smc.compose import build_setups
            
            logger.info(f"Detecting SMC patterns for {symbol}")
            
            # Detect swing points
            swing_highs, swing_lows = find_swings(data, k=settings.swing_k)
            
            # Detect market structure events
            bos_events = detect_bos(data, swing_highs, swing_lows)
            choch_events = detect_choch(data, bos_events, swing_highs, swing_lows)
            
            # Detect order blocks and other patterns
            order_blocks = find_order_blocks(data, bos_events, swing_highs, swing_lows)
            
            # For now, create empty lists for components that have issues
            liquidity_sweeps = []  # Skip for now due to array comparison issue
            fair_value_gaps = []   # Skip for now
            points_of_interest = [] # Skip for now
            
            # Build setups from detected patterns
            setups = build_setups(
                data, symbol, bos_events, choch_events, order_blocks,
                liquidity_sweeps, fair_value_gaps, points_of_interest
            )
            
            if not setups:
                logger.warning(f"No setups found for {symbol}")
                continue
            
            logger.info(f"Found {len(setups)} setups for {symbol}")
            
            # Create features
            symbol_features, _ = make_features(
                data, setups, swing_highs, swing_lows, bos_events, choch_events,
                order_blocks, liquidity_sweeps, fair_value_gaps, points_of_interest
            )
            
            # Create labels
            symbol_labels, r_multiples, metadata = make_labels(data, setups, settings.horizon_bars)
            symbol_labels = pd.Series(symbol_labels, index=[s.index for s in setups])
            
            # Align features and labels
            common_index = symbol_features.index.intersection(symbol_labels.index)
            
            if len(common_index) < 5:  # Reduce minimum for testing
                logger.warning(f"Insufficient aligned data for {symbol}: {len(common_index)} samples")
                continue
            
            aligned_features = symbol_features.loc[common_index]
            aligned_labels = symbol_labels.loc[common_index]
            
            features_list.append(aligned_features)
            labels_list.append(aligned_labels)
            
            logger.info(f"Created {len(aligned_features)} feature samples for {symbol}")
            
        except Exception as e:
            logger.error(f"Failed to create features/labels for {symbol}: {e}")
            continue
    
    if not features_list:
        raise ValueError("No features created for training")
    
    # Combine all features and labels
    features = pd.concat(features_list, ignore_index=True)
    labels = pd.concat(labels_list, ignore_index=True)
    
    # Remove NaN values
    valid_mask = ~(features.isna().any(axis=1) | labels.isna())
    features = features[valid_mask]
    labels = labels[valid_mask]
    
    logger.info(f"Total training samples: {len(features)}")
    
    if len(features) < min_samples:
        raise ValueError(f"Insufficient training samples: {len(features)} < {min_samples}")
    
    # Check label distribution
    label_counts = labels.value_counts()
    logger.info(f"Label distribution: {label_counts.to_dict()}")
    
    if len(label_counts) < 2:
        raise ValueError("Need both positive and negative labels for training")
    
    # Create training configuration
    train_config = {
        "symbols": symbols,
        "lookback_days": lookback_days,
        "model_type": model_type,
        "n_trials": n_trials,
        "test_size": test_size,
        "min_samples": min_samples,
        "timeframe": settings.timeframe,
        "training_samples": len(features),
        "positive_samples": int(label_counts.get(1, 0)),
        "negative_samples": int(label_counts.get(0, 0)),
        "feature_columns": features.columns.tolist()
    }
    
    # Train model
    logger.info("Training model")
    
    # Remove non-numeric columns for training
    feature_columns = features.select_dtypes(include=[np.number]).columns
    X_train = features[feature_columns]
    
    # Convert labels to list
    labels_list = labels.tolist()
    
    logger.info(f"Training with {len(feature_columns)} numeric features")
    
    model, calibrator, training_info = train_model(
        X=X_train,
        y=labels_list,
        validation_split=test_size,
        hyperparameter_tuning=(n_trials > 1)
    )
    
    # Generate model version
    model_version = f"smc-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    # Save model files
    output_path = Path(output_dir or settings.models_path)
    output_path.mkdir(exist_ok=True)
    
    model_path = output_path / f"{model_version}_model.joblib"
    calibrator_path = output_path / f"{model_version}_calibrator.joblib"
    features_path = output_path / f"{model_version}_features.json"
    
    joblib.dump(model, model_path)
    joblib.dump(calibrator, calibrator_path)
    
    # Save feature configuration for compatibility
    import json
    feature_config = {
        "feature_columns": feature_columns.tolist(),
        "num_features": len(feature_columns),
        "use_advanced_features": True
    }
    
    with open(features_path, 'w') as f:
        json.dump(feature_config, f, indent=2)
    
    logger.info(f"Saved model to {model_path}")
    logger.info(f"Saved feature config to {features_path}")
    
    # Save model run to database
    try:
        # Load metrics from the trained model
        models_path = Path(output_dir or settings.models_path)
        model_dir = models_path / model_version
        metrics_file = model_dir / "metrics.json"
        
        if metrics_file.exists():
            import json
            with open(metrics_file) as f:
                metrics = json.load(f)
        else:
            metrics = {}
        
        db.save_model_run(
            version=model_version,
            config=train_config,
            metrics=metrics,
            model_path=str(model_dir),
            notes=notes,
            set_active=True
        )
        
        logger.info(f"Saved model run {model_version} to database")
        
    except Exception as e:
        logger.error(f"Failed to save model run to database: {e}")
    
    logger.info(f"Model retraining completed: {model_version}")
    
    return model_version


if __name__ == "__main__":
    main()