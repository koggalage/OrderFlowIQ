"""ML model training pipeline."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV

from smc_signals.config import get_settings
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)

try:
    import lightgbm as lgb
    LIGHTGBM_AVAILABLE = True
except ImportError:
    logger.warning("LightGBM not available, falling back to XGBoost")
    try:
        import xgboost as xgb
        LIGHTGBM_AVAILABLE = False
    except ImportError:
        raise ImportError("Neither LightGBM nor XGBoost available")


def train_model(
    X: pd.DataFrame,
    y: List[int],
    sample_weights: Optional[List[float]] = None,
    validation_split: float = 0.2,
    hyperparameter_tuning: bool = True
) -> Tuple[Any, Any, Dict]:
    """Train SMC signal classification model.
    
    Args:
        X: Feature matrix
        y: Target labels
        sample_weights: Optional sample weights
        validation_split: Fraction for validation
        hyperparameter_tuning: Whether to tune hyperparameters
        
    Returns:
        Tuple of (model, calibrator, training_info)
    """
    settings = get_settings()
    
    if len(X) != len(y):
        raise ValueError(f"Feature and target length mismatch: {len(X)} vs {len(y)}")
    
    # Time-based train/validation split
    split_idx = int(len(X) * (1 - validation_split))
    X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_val = y[:split_idx], y[split_idx:]
    
    if sample_weights:
        weights_train = sample_weights[:split_idx]
        weights_val = sample_weights[split_idx:]
    else:
        weights_train = None
        weights_val = None
    
    logger.info(f"Training split: {len(X_train)} train, {len(X_val)} validation")
    
    # Select and configure model
    if LIGHTGBM_AVAILABLE:
        model = create_lightgbm_model(settings)
    else:
        model = create_xgboost_model(settings)
    
    # Hyperparameter tuning
    if hyperparameter_tuning and len(X_train) > 100:
        model = tune_hyperparameters(model, X_train, y_train, weights_train)
    
    # Train model
    logger.info("Training model...")
    
    if LIGHTGBM_AVAILABLE:
        model.fit(
            X_train, y_train,
            sample_weight=weights_train,
            eval_set=[(X_val, y_val)],
            eval_sample_weight=[weights_val] if weights_val else None,
            callbacks=[lgb.early_stopping(50), lgb.log_evaluation(0)]
        )
    else:
        model.fit(
            X_train, y_train,
            sample_weight=weights_train,
            eval_set=[(X_val, y_val)],
            sample_weight_eval_set=[weights_val] if weights_val else None,
            early_stopping_rounds=50,
            verbose=False
        )
    
    # Probability calibration
    logger.info("Calibrating probabilities...")
    
    # Determine CV folds based on sample size and class distribution
    min_class_count = min(y_val.count(0), y_val.count(1))
    cv_folds = min(3, max(2, min_class_count))  # Use 2-3 folds based on data
    
    if min_class_count < 2:
        logger.warning(f"Too few samples for calibration (min class: {min_class_count}), skipping...")
        calibrator = None
    else:
        logger.info(f"Using {cv_folds}-fold CV for calibration")
        calibrator = CalibratedClassifierCV(
            model, method="isotonic", cv=cv_folds
        )
        calibrator.fit(X_val, y_val, sample_weight=weights_val)
    
    # Evaluate model
    training_info = evaluate_model(model, calibrator, X_train, y_train, X_val, y_val)
    
    return model, calibrator, training_info


def create_lightgbm_model(settings: Any) -> lgb.LGBMClassifier:
    """Create LightGBM classifier."""
    return lgb.LGBMClassifier(
        n_estimators=settings.n_estimators,
        max_depth=settings.max_depth,
        learning_rate=settings.learning_rate,
        num_leaves=31,
        min_child_samples=20,
        subsample=0.8,
        colsample_bytree=0.8,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
        importance_type="gain"
    )


def create_xgboost_model(settings: Any) -> Any:
    """Create XGBoost classifier."""
    return xgb.XGBClassifier(
        n_estimators=settings.n_estimators,
        max_depth=settings.max_depth,
        learning_rate=settings.learning_rate,
        min_child_weight=5,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=1.0,  # Will be adjusted for class imbalance
        random_state=42,
        n_jobs=-1,
        eval_metric="logloss"
    )


def tune_hyperparameters(
    model: Any,
    X_train: pd.DataFrame,
    y_train: List[int],
    sample_weights: Optional[List[float]] = None
) -> Any:
    """Tune model hyperparameters using grid search."""
    logger.info("Tuning hyperparameters...")
    
    if LIGHTGBM_AVAILABLE:
        param_grid = {
            "num_leaves": [15, 31, 63],
            "max_depth": [4, 6, 8],
            "min_child_samples": [10, 20, 30],
            "learning_rate": [0.05, 0.1, 0.15]
        }
    else:
        param_grid = {
            "max_depth": [4, 6, 8],
            "min_child_weight": [3, 5, 7],
            "learning_rate": [0.05, 0.1, 0.15],
            "subsample": [0.7, 0.8, 0.9]
        }
    
    # Use TimeSeriesSplit for temporal data
    tscv = TimeSeriesSplit(n_splits=3)
    
    grid_search = GridSearchCV(
        model, param_grid,
        cv=tscv,
        scoring="f1",
        n_jobs=-1,
        verbose=0
    )
    
    grid_search.fit(X_train, y_train, sample_weight=sample_weights)
    
    logger.info(f"Best parameters: {grid_search.best_params_}")
    return grid_search.best_estimator_


def evaluate_model(
    model: Any,
    calibrator: Any,
    X_train: pd.DataFrame,
    y_train: List[int],
    X_val: pd.DataFrame,
    y_val: List[int]
) -> Dict:
    """Evaluate trained model performance."""
    # Predictions
    y_train_pred = model.predict(X_train)
    y_val_pred = model.predict(X_val)
    
    # Calibrated probabilities
    if calibrator is not None:
        y_train_prob = calibrator.predict_proba(X_train)[:, 1]
        y_val_prob = calibrator.predict_proba(X_val)[:, 1]
    else:
        # Fall back to raw model probabilities
        y_train_prob = model.predict_proba(X_train)[:, 1]
        y_val_prob = model.predict_proba(X_val)[:, 1]
    
    # Classification reports
    train_report = classification_report(y_train, y_train_pred, output_dict=True)
    val_report = classification_report(y_val, y_val_pred, output_dict=True)
    
    # Feature importance
    if hasattr(model, "feature_importances_"):
        feature_importance = dict(zip(X_train.columns, model.feature_importances_))
        top_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:20]
    else:
        top_features = []
    
    training_info = {
        "train_accuracy": train_report["accuracy"],
        "val_accuracy": val_report["accuracy"],
        "train_f1": train_report["weighted avg"]["f1-score"],
        "val_f1": val_report["weighted avg"]["f1-score"],
        "train_precision": train_report["weighted avg"]["precision"],
        "val_precision": val_report["weighted avg"]["precision"],
        "train_recall": train_report["weighted avg"]["recall"],
        "val_recall": val_report["weighted avg"]["recall"],
        "feature_count": len(X_train.columns),
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "top_features": top_features,
        "model_type": "LightGBM" if LIGHTGBM_AVAILABLE else "XGBoost"
    }
    
    logger.info(f"Model validation accuracy: {val_report['accuracy']:.3f}")
    logger.info(f"Model validation F1: {val_report['weighted avg']['f1-score']:.3f}")
    
    return training_info


def save_model_artifacts(
    model: Any,
    calibrator: Any,
    training_info: Dict,
    feature_columns: List[str],
    symbols: List[str],
    timeframe: str,
    model_dir: Optional[Path] = None
) -> str:
    """Save model artifacts to disk.
    
    Args:
        model: Trained model
        calibrator: Calibrated classifier
        training_info: Training metrics and info
        feature_columns: List of feature column names
        symbols: Training symbols
        timeframe: Training timeframe
        model_dir: Optional model directory
        
    Returns:
        Model version string
    """
    settings = get_settings()
    
    if model_dir is None:
        model_dir = settings.get_data_dir() / "models"
    
    model_dir.mkdir(exist_ok=True)
    
    # Generate version string
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    version = f"smc_model_{timestamp}"
    
    # Save model
    model_path = model_dir / f"{version}_model.pkl"
    joblib.dump(model, model_path)
    
    # Save calibrator
    calibrator_path = model_dir / f"{version}_calibrator.pkl"
    joblib.dump(calibrator, calibrator_path)
    
    # Save feature configuration
    feature_config = {
        "feature_columns": feature_columns,
        "feature_count": len(feature_columns),
        "version": version,
        "created_at": datetime.now().isoformat(),
        "symbols": symbols,
        "timeframe": timeframe
    }
    
    feature_config_path = model_dir / f"{version}_features.json"
    with open(feature_config_path, "w") as f:
        json.dump(feature_config, f, indent=2)
    
    # Save training info
    run_info = {
        "version": version,
        "trained_at": datetime.now().isoformat(),
        "symbols": symbols,
        "timeframe": timeframe,
        "training_info": training_info,
        "feature_config": feature_config,
        "model_path": str(model_path),
        "calibrator_path": str(calibrator_path),
        "feature_config_path": str(feature_config_path)
    }
    
    run_info_path = model_dir / f"{version}_run.json"
    with open(run_info_path, "w") as f:
        json.dump(run_info, f, indent=2)
    
    logger.info(f"Saved model artifacts with version: {version}")
    return version


def load_model_artifacts(
    version: str,
    model_dir: Optional[Path] = None
) -> Tuple[Any, Any, Dict]:
    """Load model artifacts from disk.
    
    Args:
        version: Model version string
        model_dir: Optional model directory
        
    Returns:
        Tuple of (model, calibrator, feature_config)
    """
    if model_dir is None:
        model_dir = Path("models")  # Use the actual models directory
    
    # Load model
    model_path = model_dir / f"{version}_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found: {model_path}")
    
    model = joblib.load(model_path)
    
    # Load calibrator
    calibrator_path = model_dir / f"{version}_calibrator.joblib"
    if not calibrator_path.exists():
        raise FileNotFoundError(f"Calibrator file not found: {calibrator_path}")
    
    calibrator = joblib.load(calibrator_path)
    
    # Load feature config
    feature_config_path = model_dir / f"{version}_features.json"
    if feature_config_path.exists():
        with open(feature_config_path, "r") as f:
            feature_config = json.load(f)
    else:
        # Create a basic feature config if the file doesn't exist
        logger.warning(f"Feature config not found: {feature_config_path}, using default")
        feature_config = {
            "feature_columns": ["returns", "volume", "volatility", "sma_20", "rsi"],
            "target_column": "target",
            "created_at": "unknown"
        }
    
    logger.info(f"Loaded model artifacts for version: {version}")
    return model, calibrator, feature_config


def get_latest_model_version(model_dir: Optional[Path] = None) -> Optional[str]:
    """Get the latest model version.
    
    Args:
        model_dir: Optional model directory
        
    Returns:
        Latest model version or None if no models found
    """
    if model_dir is None:
        model_dir = Path("models")  # Use the actual models directory
    
    if not model_dir.exists():
        return None
    
    # Find all model files - look for joblib files with the correct pattern
    model_files = list(model_dir.glob("smc-*_model.joblib"))
    
    if not model_files:
        return None
    
    # Extract versions and sort by timestamp
    versions = []
    for model_file in model_files:
        filename = model_file.stem
        if filename.endswith("_model"):
            version = filename[:-6]  # Remove "_model" suffix
            versions.append(version)
    
    if not versions:
        return None
    
    # Sort by timestamp (assuming format smc-YYYYMMDD-HHMMSS)
    versions.sort(reverse=True)
    
    return versions[0]