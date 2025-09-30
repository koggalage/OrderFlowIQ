"""Model prediction and signal generation."""

from typing import Any, Dict, List, Tuple

import pandas as pd
from smc_signals.ml.train import load_model_artifacts, get_latest_model_version
from smc_signals.smc.compose import SmcSetup
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def predict_setups(
    setups: List[SmcSetup],
    features: pd.DataFrame,
    model_version: str | None = None
) -> List[Dict]:
    """Generate predictions for SMC setups.
    
    Args:
        setups: List of SMC setups
        features: Feature matrix
        model_version: Model version to use (latest if None)
        
    Returns:
        List of prediction dictionaries
    """
    if not setups:
        logger.warning("No setups provided for prediction")
        return []
    
    # Load model
    if model_version is None:
        model_version = get_latest_model_version()
        if model_version is None:
            raise ValueError("No trained model available")
    
    model, calibrator, feature_config = load_model_artifacts(model_version)
    
    # Prepare features
    X = prepare_features_for_prediction(features, feature_config["feature_columns"])
    
    if len(X) != len(setups):
        raise ValueError(f"Feature count ({len(X)}) != setup count ({len(setups)})")
    
    # Generate predictions
    raw_probabilities = model.predict_proba(X)[:, 1]
    calibrated_probabilities = calibrator.predict_proba(X)[:, 1]
    binary_predictions = calibrator.predict(X)
    
    # Create prediction results
    predictions = []
    
    for i, setup in enumerate(setups):
        prediction = {
            "setup_index": setup.index,
            "symbol": setup.symbol,
            "direction": setup.direction,
            "entry_price": setup.entry_price,
            "stop_loss": setup.stop_loss,
            "take_profit": setup.take_profit,
            "risk_reward": setup.risk_reward,
            "sl_pips": setup.sl_pips,
            "tp_pips": setup.tp_pips,
            "breakeven_win_rate": setup.breakeven_win_rate,
            "risk_percentage": setup.risk_percentage,
            "reward_percentage": setup.reward_percentage,
            "entry_reason": setup.entry_reason,
            "sl_reason": setup.sl_reason,
            "tp_reason": setup.tp_reason,
            "raw_probability": float(raw_probabilities[i]),
            "calibrated_probability": float(calibrated_probabilities[i]),
            "confidence": float(calibrated_probabilities[i] * 100),  # Convert to percentage
            "binary_prediction": int(binary_predictions[i]),
            "model_version": model_version,
            "setup_type": setup.setup_type,
            "confluence_score": setup.confluence_score,
            "setup_strength": setup.setup_strength,
            "session": setup.session,
            "market_structure": setup.market_structure
        }
        
        predictions.append(prediction)
    
    logger.info(f"Generated {len(predictions)} predictions using model {model_version}")
    
    return predictions


def prepare_features_for_prediction(
    features: pd.DataFrame,
    expected_columns: List[str]
) -> pd.DataFrame:
    """Prepare features for model prediction.
    
    Args:
        features: Raw features DataFrame
        expected_columns: Expected feature columns from training
        
    Returns:
        Prepared features DataFrame
    """
    # Select only the columns used in training - filter to numeric only
    available_columns = [col for col in expected_columns if col in features.columns]
    missing_columns = [col for col in expected_columns if col not in features.columns]
    
    if missing_columns:
        logger.warning(f"Missing feature columns: {missing_columns}")
    
    # Create feature matrix with expected columns (numeric only)
    X = pd.DataFrame(index=features.index)
    
    for col in expected_columns:
        if col in features.columns:
            # Ensure numeric data type
            try:
                X[col] = pd.to_numeric(features[col], errors='coerce').fillna(0.0)
            except:
                X[col] = 0.0
        else:
            # Fill missing columns with default values
            X[col] = 0.0
    
    # Handle missing values
    X = X.fillna(0.0)
    
    return X


def filter_predictions_by_confidence(
    predictions: List[Dict],
    min_confidence: float = 65.0
) -> List[Dict]:
    """Filter predictions by minimum confidence threshold.
    
    Args:
        predictions: List of prediction dictionaries
        min_confidence: Minimum confidence percentage
        
    Returns:
        Filtered predictions
    """
    filtered = [pred for pred in predictions if pred["confidence"] >= min_confidence]
    
    logger.info(f"Filtered {len(predictions)} predictions to {len(filtered)} above {min_confidence}% confidence")
    
    return filtered


def rank_predictions_by_quality(predictions: List[Dict]) -> List[Dict]:
    """Rank predictions by quality score.
    
    Args:
        predictions: List of prediction dictionaries
        
    Returns:
        Ranked predictions (highest quality first)
    """
    def calculate_quality_score(pred: Dict) -> float:
        """Calculate composite quality score."""
        score = 0.0
        
        # Confidence (40% weight)
        score += pred["confidence"] * 0.4
        
        # Risk-reward ratio (25% weight)
        rr_score = min(100, max(0, (pred["risk_reward"] - 1.0) * 50))
        score += rr_score * 0.25
        
        # Confluence score (20% weight)
        confluence_score = pred.get("confluence_score", 65.0)  # Default to 65 if missing
        score += confluence_score * 100 * 0.20
        
        # Setup strength (15% weight)
        setup_strength = pred.get("setup_strength", 0.7)  # Default to 0.7 if missing
        score += setup_strength * 100 * 0.15
        
        return score
    
    # Add quality scores
    for pred in predictions:
        pred["quality_score"] = calculate_quality_score(pred)
    
    # Sort by quality score
    ranked = sorted(predictions, key=lambda x: x["quality_score"], reverse=True)
    
    # Add rank
    for i, pred in enumerate(ranked):
        pred["rank"] = i + 1
    
    return ranked


def generate_signal_reasoning(
    setup: SmcSetup,
    prediction: Dict,
    features: pd.Series
) -> str:
    """Generate human-readable reasoning for a signal.
    
    Args:
        setup: SMC setup
        prediction: Prediction dictionary
        features: Feature values for this setup
        
    Returns:
        Reasoning text
    """
    reasoning_parts = []
    
    # Market structure bias
    if setup.market_structure == "BULLISH":
        reasoning_parts.append("Bullish market structure")
    elif setup.market_structure == "BEARISH":
        reasoning_parts.append("Bearish market structure")
    
    # SMC patterns
    if setup.liquidity_sweeps:
        sweep_direction = setup.liquidity_sweeps[0].direction.lower()
        reasoning_parts.append(f"{sweep_direction} liquidity sweep")
    
    if setup.bos_events:
        bos_direction = setup.bos_events[-1].direction.lower()
        reasoning_parts.append(f"{bos_direction} BOS confirmation")
    
    if setup.order_blocks:
        ob_direction = setup.order_blocks[0].direction.lower()
        ob_strength = setup.order_blocks[0].strength
        reasoning_parts.append(f"Strong {ob_direction} OB (strength: {ob_strength:.2f})")
    
    # Session context
    if setup.session in ["LONDON", "NY"]:
        reasoning_parts.append(f"{setup.session} session")
    
    # Round number proximity
    if setup.round_number_proximity > 0.5:
        reasoning_parts.append("Near round number")
    
    # Technical confluence
    if features.get("ema_bullish_alignment", 0) == 1 and setup.direction == "LONG":
        reasoning_parts.append("EMA alignment bullish")
    elif features.get("ema_bullish_alignment", 0) == 0 and setup.direction == "SHORT":
        reasoning_parts.append("EMA alignment bearish")
    
    # Risk management
    reasoning_parts.append(f"R:R {setup.risk_reward:.1f}")
    
    # Combine into readable text
    if not reasoning_parts:
        return f"{setup.direction} setup with {prediction['confidence']:.1f}% confidence"
    
    main_reasoning = " + ".join(reasoning_parts[:3])  # Top 3 factors
    
    if len(reasoning_parts) > 3:
        additional = f" + {len(reasoning_parts) - 3} more factors"
        return main_reasoning + additional
    else:
        return main_reasoning


def create_signal_summary(predictions: List[Dict]) -> Dict:
    """Create summary statistics for signals.
    
    Args:
        predictions: List of prediction dictionaries
        
    Returns:
        Summary dictionary
    """
    if not predictions:
        return {"total_signals": 0}
    
    summary = {
        "total_signals": len(predictions),
        "long_signals": len([p for p in predictions if p["direction"] == "LONG"]),
        "short_signals": len([p for p in predictions if p["direction"] == "SHORT"]),
        "avg_confidence": sum(p["confidence"] for p in predictions) / len(predictions),
        "avg_risk_reward": sum(p["risk_reward"] for p in predictions) / len(predictions),
        "symbols": list(set(p["symbol"] for p in predictions)),
        "confidence_distribution": {}
    }
    
    # Confidence distribution
    confidence_buckets = {"70-79": 0, "80-89": 0, "90-95": 0, "95+": 0}
    
    for pred in predictions:
        conf = pred["confidence"]
        if 70 <= conf < 80:
            confidence_buckets["70-79"] += 1
        elif 80 <= conf < 90:
            confidence_buckets["80-89"] += 1
        elif 90 <= conf < 95:
            confidence_buckets["90-95"] += 1
        elif conf >= 95:
            confidence_buckets["95+"] += 1
    
    summary["confidence_distribution"] = confidence_buckets
    
    return summary