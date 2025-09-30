"""Target label generation for ML model training."""

from typing import Dict, List, Tuple

import pandas as pd
from smc_signals.smc.compose import SmcSetup
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def make_labels(
    df: pd.DataFrame,
    setups: List[SmcSetup],
    horizon_bars: int = 24
) -> Tuple[List[int], List[float], Dict[int, Dict]]:
    """Create target labels for SMC setups.
    
    Args:
        df: OHLCV DataFrame
        setups: List of SMC setups
        horizon_bars: Number of bars to evaluate for label
        
    Returns:
        Tuple of (labels, r_multiples, label_metadata)
        - labels: 1 for successful setups, 0 for failed
        - r_multiples: Realized R-multiple for each setup
        - label_metadata: Additional information about label generation
    """
    labels = []
    r_multiples = []
    label_metadata = {}
    
    for setup in setups:
        try:
            label, r_multiple, metadata = evaluate_setup_outcome(
                df, setup, horizon_bars
            )
            
            labels.append(label)
            r_multiples.append(r_multiple)
            label_metadata[setup.index] = metadata
            
        except Exception as e:
            logger.error(f"Failed to evaluate setup at {setup.index}: {e}")
            # Default to failed setup
            labels.append(0)
            r_multiples.append(-1.0)
            label_metadata[setup.index] = {"error": str(e)}
    
    success_rate = sum(labels) / len(labels) if labels else 0.0
    avg_r_multiple = sum(r_multiples) / len(r_multiples) if r_multiples else 0.0
    
    logger.info(f"Generated {len(labels)} labels: {success_rate:.2%} success rate, {avg_r_multiple:.2f} avg R-multiple")
    
    return labels, r_multiples, label_metadata


def evaluate_setup_outcome(
    df: pd.DataFrame,
    setup: SmcSetup,
    horizon_bars: int
) -> Tuple[int, float, Dict]:
    """Evaluate the outcome of a single setup.
    
    Args:
        df: OHLCV DataFrame
        setup: SMC setup to evaluate
        horizon_bars: Number of bars to evaluate
        
    Returns:
        Tuple of (label, r_multiple, metadata)
        - label: 1 if successful, 0 if failed
        - r_multiple: Realized R-multiple
        - metadata: Additional outcome information
    """
    setup_idx = setup.index
    end_idx = min(len(df), setup_idx + horizon_bars + 1)
    
    if end_idx <= setup_idx + 1:
        # Not enough future data
        return 0, -1.0, {"reason": "insufficient_future_data"}
    
    # Extract price path after setup
    future_bars = df.iloc[setup_idx + 1:end_idx]
    
    if len(future_bars) == 0:
        return 0, -1.0, {"reason": "no_future_bars"}
    
    # Simulate trade execution
    entry_price = setup.entry_price
    stop_loss = setup.stop_loss
    take_profit = setup.take_profit
    direction = setup.direction
    
    # Track price movement
    outcome = simulate_trade_path(
        future_bars, entry_price, stop_loss, take_profit, direction
    )
    
    # Calculate label and R-multiple
    if outcome["outcome"] == "TP_HIT":
        label = 1
        r_multiple = outcome["r_multiple"]
    elif outcome["outcome"] == "SL_HIT":
        label = 0
        r_multiple = outcome["r_multiple"]
    else:
        # Neither TP nor SL hit within horizon
        label = 0
        r_multiple = outcome["unrealized_r"]
    
    metadata = {
        "outcome": outcome["outcome"],
        "hit_bar": outcome["hit_bar"],
        "exit_price": outcome["exit_price"],
        "max_favorable": outcome["max_favorable_r"],
        "max_adverse": outcome["max_adverse_r"],
        "bars_to_outcome": outcome["bars_to_outcome"]
    }
    
    return label, r_multiple, metadata


def simulate_trade_path(
    future_bars: pd.DataFrame,
    entry_price: float,
    stop_loss: float,
    take_profit: float,
    direction: str
) -> Dict:
    """Simulate trade execution through price path.
    
    Args:
        future_bars: Future OHLCV bars
        entry_price: Entry price
        stop_loss: Stop loss price
        take_profit: Take profit price
        direction: Trade direction ('LONG' or 'SHORT')
        
    Returns:
        Dictionary with outcome details
    """
    risk = abs(entry_price - stop_loss)
    max_favorable_r = 0.0
    max_adverse_r = 0.0
    
    for i, (_, bar) in enumerate(future_bars.iterrows()):
        high = bar["high"]
        low = bar["low"]
        close = bar["close"]
        
        if direction == "LONG":
            # Check for stop loss hit first (conservative)
            if low <= stop_loss:
                return {
                    "outcome": "SL_HIT",
                    "hit_bar": i,
                    "exit_price": stop_loss,
                    "r_multiple": -1.0,
                    "max_favorable_r": max_favorable_r,
                    "max_adverse_r": max_adverse_r,
                    "bars_to_outcome": i + 1
                }
            
            # Check for take profit hit
            if high >= take_profit:
                reward = take_profit - entry_price
                r_multiple = reward / risk if risk > 0 else 0
                return {
                    "outcome": "TP_HIT",
                    "hit_bar": i,
                    "exit_price": take_profit,
                    "r_multiple": r_multiple,
                    "max_favorable_r": max_favorable_r,
                    "max_adverse_r": max_adverse_r,
                    "bars_to_outcome": i + 1
                }
            
            # Update running P&L
            favorable_move = high - entry_price
            adverse_move = entry_price - low
            
            if risk > 0:
                max_favorable_r = max(max_favorable_r, favorable_move / risk)
                max_adverse_r = max(max_adverse_r, adverse_move / risk)
        
        else:  # SHORT
            # Check for stop loss hit first
            if high >= stop_loss:
                return {
                    "outcome": "SL_HIT",
                    "hit_bar": i,
                    "exit_price": stop_loss,
                    "r_multiple": -1.0,
                    "max_favorable_r": max_favorable_r,
                    "max_adverse_r": max_adverse_r,
                    "bars_to_outcome": i + 1
                }
            
            # Check for take profit hit
            if low <= take_profit:
                reward = entry_price - take_profit
                r_multiple = reward / risk if risk > 0 else 0
                return {
                    "outcome": "TP_HIT",
                    "hit_bar": i,
                    "exit_price": take_profit,
                    "r_multiple": r_multiple,
                    "max_favorable_r": max_favorable_r,
                    "max_adverse_r": max_adverse_r,
                    "bars_to_outcome": i + 1
                }
            
            # Update running P&L
            favorable_move = entry_price - low
            adverse_move = high - entry_price
            
            if risk > 0:
                max_favorable_r = max(max_favorable_r, favorable_move / risk)
                max_adverse_r = max(max_adverse_r, adverse_move / risk)
    
    # Neither TP nor SL hit within horizon
    final_price = future_bars.iloc[-1]["close"]
    
    if direction == "LONG":
        unrealized_pnl = final_price - entry_price
    else:
        unrealized_pnl = entry_price - final_price
    
    unrealized_r = unrealized_pnl / risk if risk > 0 else 0
    
    return {
        "outcome": "NO_HIT",
        "hit_bar": -1,
        "exit_price": final_price,
        "r_multiple": unrealized_r,
        "unrealized_r": unrealized_r,
        "max_favorable_r": max_favorable_r,
        "max_adverse_r": max_adverse_r,
        "bars_to_outcome": len(future_bars)
    }


def analyze_label_distribution(
    labels: List[int],
    r_multiples: List[float],
    metadata: Dict[int, Dict]
) -> Dict:
    """Analyze the distribution of generated labels.
    
    Args:
        labels: List of binary labels
        r_multiples: List of R-multiples
        metadata: Label metadata
        
    Returns:
        Analysis dictionary
    """
    if not labels:
        return {"error": "No labels to analyze"}
    
    analysis = {}
    
    # Basic statistics
    total_setups = len(labels)
    successful_setups = sum(labels)
    success_rate = successful_setups / total_setups
    
    analysis["total_setups"] = total_setups
    analysis["successful_setups"] = successful_setups
    analysis["success_rate"] = success_rate
    
    # R-multiple statistics
    winning_r_multiples = [r for r, label in zip(r_multiples, labels) if label == 1]
    losing_r_multiples = [r for r, label in zip(r_multiples, labels) if label == 0]
    
    analysis["avg_r_multiple"] = sum(r_multiples) / len(r_multiples)
    analysis["avg_winning_r"] = sum(winning_r_multiples) / len(winning_r_multiples) if winning_r_multiples else 0
    analysis["avg_losing_r"] = sum(losing_r_multiples) / len(losing_r_multiples) if losing_r_multiples else 0
    
    # Outcome distribution
    outcomes = {}
    bars_to_outcome = []
    
    for meta in metadata.values():
        if "outcome" in meta:
            outcome = meta["outcome"]
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
            
            if meta.get("bars_to_outcome", 0) > 0:
                bars_to_outcome.append(meta["bars_to_outcome"])
    
    analysis["outcome_distribution"] = outcomes
    analysis["avg_bars_to_outcome"] = sum(bars_to_outcome) / len(bars_to_outcome) if bars_to_outcome else 0
    
    # Risk/reward analysis
    if winning_r_multiples and losing_r_multiples:
        gross_profit = sum(r for r in winning_r_multiples if r > 0)
        gross_loss = abs(sum(r for r in losing_r_multiples if r < 0))
        
        analysis["profit_factor"] = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        analysis["expectancy"] = analysis["avg_r_multiple"]
    
    return analysis


def create_balanced_labels(
    labels: List[int],
    r_multiples: List[float],
    balance_method: str = "undersample"
) -> Tuple[List[int], List[int]]:
    """Create balanced labels for training.
    
    Args:
        labels: Original labels
        r_multiples: R-multiples
        balance_method: Method to balance ('undersample', 'threshold')
        
    Returns:
        Tuple of (balanced_labels, selected_indices)
    """
    if not labels:
        return [], []
    
    positive_indices = [i for i, label in enumerate(labels) if label == 1]
    negative_indices = [i for i, label in enumerate(labels) if label == 0]
    
    if balance_method == "undersample":
        # Undersample the majority class
        min_count = min(len(positive_indices), len(negative_indices))
        
        selected_positive = positive_indices[:min_count]
        selected_negative = negative_indices[:min_count]
        
        selected_indices = selected_positive + selected_negative
        selected_labels = [1] * len(selected_positive) + [0] * len(selected_negative)
        
    elif balance_method == "threshold":
        # Use R-multiple threshold for better balance
        threshold_r = 0.5  # Require at least 0.5R to be considered positive
        
        new_labels = []
        selected_indices = []
        
        for i, (label, r_mult) in enumerate(zip(labels, r_multiples)):
            if label == 1 and r_mult >= threshold_r:
                new_labels.append(1)
                selected_indices.append(i)
            elif label == 0 and r_mult <= -0.5:  # Clear losers
                new_labels.append(0)
                selected_indices.append(i)
            # Skip borderline cases
        
        selected_labels = new_labels
    
    else:
        # No balancing
        selected_indices = list(range(len(labels)))
        selected_labels = labels
    
    logger.info(f"Balanced labels: {len(selected_labels)} samples ({sum(selected_labels)} positive)")
    
    return selected_labels, selected_indices


def validate_labels(
    df: pd.DataFrame,
    setups: List[SmcSetup],
    labels: List[int],
    r_multiples: List[float]
) -> Dict:
    """Validate generated labels for consistency.
    
    Args:
        df: OHLCV DataFrame
        setups: List of setups
        labels: Generated labels
        r_multiples: Generated R-multiples
        
    Returns:
        Validation results
    """
    validation = {"errors": [], "warnings": []}
    
    # Check length consistency
    if len(setups) != len(labels):
        validation["errors"].append(f"Setup count ({len(setups)}) != label count ({len(labels)})")
    
    if len(labels) != len(r_multiples):
        validation["errors"].append(f"Label count ({len(labels)}) != R-multiple count ({len(r_multiples)})")
    
    # Check for invalid values
    for i, (label, r_mult) in enumerate(zip(labels, r_multiples)):
        if label not in [0, 1]:
            validation["errors"].append(f"Invalid label at index {i}: {label}")
        
        if not isinstance(r_mult, (int, float)) or not (-10 <= r_mult <= 10):
            validation["warnings"].append(f"Suspicious R-multiple at index {i}: {r_mult}")
    
    # Check logical consistency
    positive_labels = [i for i, label in enumerate(labels) if label == 1]
    negative_r_positives = [i for i in positive_labels if r_multiples[i] < 0]
    
    if negative_r_positives:
        validation["warnings"].append(f"Positive labels with negative R-multiples: {len(negative_r_positives)} cases")
    
    # Check setup timing
    for i, setup in enumerate(setups):
        if setup.index >= len(df):
            validation["errors"].append(f"Setup {i} index {setup.index} out of bounds (df length: {len(df)})")
    
    validation["is_valid"] = len(validation["errors"]) == 0
    validation["total_setups"] = len(setups)
    validation["total_labels"] = len(labels)
    
    return validation