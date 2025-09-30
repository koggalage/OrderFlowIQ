"""Feature engineering for ML model training."""

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from smc_signals.smc.bos import BosEvent
from smc_signals.smc.choch import ChochEvent
from smc_signals.smc.compose import SmcSetup
from smc_signals.smc.fvg import FairValueGap
from smc_signals.smc.liquidity import LiquiditySweep
from smc_signals.smc.ob import OrderBlock
from smc_signals.smc.poi import PointOfInterest
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def make_features(
    df: pd.DataFrame,
    setups: List[SmcSetup],
    swing_highs: List[int],
    swing_lows: List[int],
    bos_events: List[BosEvent],
    choch_events: List[ChochEvent],
    order_blocks: List[OrderBlock],
    liquidity_sweeps: List[LiquiditySweep],
    fair_value_gaps: List[FairValueGap],
    points_of_interest: List[PointOfInterest]
) -> Tuple[pd.DataFrame, List[int]]:
    """Create features for ML model training.
    
    Args:
        df: OHLCV DataFrame with all SMC features
        setups: List of SMC setups
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        bos_events: List of BOS events
        choch_events: List of CHoCH events
        order_blocks: List of order blocks
        liquidity_sweeps: List of liquidity sweeps
        fair_value_gaps: List of fair value gaps
        points_of_interest: List of points of interest
        
    Returns:
        Tuple of (feature_dataframe, setup_indices)
    """
    if not setups:
        logger.warning("No setups provided for feature engineering")
        return pd.DataFrame(), []
    
    features_list = []
    setup_indices = []
    
    for setup in setups:
        try:
            # Get features at setup time (no future leakage)
            setup_features = extract_setup_features(
                df, setup, swing_highs, swing_lows, bos_events, choch_events,
                order_blocks, liquidity_sweeps, fair_value_gaps, points_of_interest
            )
            
            features_list.append(setup_features)
            setup_indices.append(setup.index)
            
        except Exception as e:
            logger.error(f"Failed to extract features for setup at {setup.index}: {e}")
            continue
    
    if not features_list:
        logger.warning("No valid features extracted")
        return pd.DataFrame(), []
    
    # Create features DataFrame
    X = pd.DataFrame(features_list, index=setup_indices)
    
    # Add meta information
    X["symbol"] = [setups[i].symbol for i in range(len(features_list))]
    X["direction"] = [setups[i].direction for i in range(len(features_list))]
    
    logger.info(f"Created {len(X)} feature rows with {len(X.columns)} features")
    return X, setup_indices


def extract_setup_features(
    df: pd.DataFrame,
    setup: SmcSetup,
    swing_highs: List[int],
    swing_lows: List[int],
    bos_events: List[BosEvent],
    choch_events: List[ChochEvent],
    order_blocks: List[OrderBlock],
    liquidity_sweeps: List[LiquiditySweep],
    fair_value_gaps: List[FairValueGap],
    points_of_interest: List[PointOfInterest]
) -> Dict[str, float]:
    """Extract features for a single setup (no future leakage).
    
    Args:
        df: OHLCV DataFrame
        setup: SMC setup
        Various SMC detection results
        
    Returns:
        Dictionary of feature values
    """
    features = {}
    setup_idx = setup.index
    
    if setup_idx >= len(df):
        raise ValueError(f"Setup index {setup_idx} out of bounds")
    
    current_bar = df.iloc[setup_idx]
    current_price = current_bar["close"]
    atr = current_bar.get("atr", 0.001)
    
    # 1. Price action features
    features.update(extract_price_action_features(df, setup_idx))
    
    # 2. SMC structure features
    features.update(extract_smc_structure_features(
        df, setup_idx, swing_highs, swing_lows, bos_events, choch_events
    ))
    
    # 3. Order block features
    features.update(extract_order_block_features(
        setup, order_blocks, current_price, atr
    ))
    
    # 4. Liquidity features
    features.update(extract_liquidity_features(
        setup, liquidity_sweeps, current_price, atr
    ))
    
    # 5. Session and time features
    features.update(extract_session_features(current_bar))
    
    # 6. Technical indicator features
    features.update(extract_technical_features(df, setup_idx))
    
    # 7. Setup-specific features
    features.update(extract_setup_specific_features(setup))
    
    # 8. Market context features
    features.update(extract_market_context_features(
        df, setup_idx, points_of_interest
    ))
    
    return features


def extract_price_action_features(df: pd.DataFrame, idx: int) -> Dict[str, float]:
    """Extract price action features."""
    features = {}
    
    if idx < 20:  # Need enough history
        return features
    
    current_bar = df.iloc[idx]
    recent_bars = df.iloc[max(0, idx-20):idx+1]
    
    # Current bar characteristics
    features["body_range_ratio"] = current_bar.get("body_range_ratio", 0.0)
    features["upper_wick_ratio"] = current_bar.get("upper_wick_ratio", 0.0)
    features["lower_wick_ratio"] = current_bar.get("lower_wick_ratio", 0.0)
    
    # Range expansion
    avg_range = recent_bars["range"].mean()
    if avg_range > 0:
        features["range_expansion"] = current_bar["range"] / avg_range
    else:
        features["range_expansion"] = 1.0
    
    # Volume characteristics
    if "volume" in df.columns:
        avg_volume = recent_bars["volume"].mean()
        if avg_volume > 0:
            features["volume_ratio"] = current_bar["volume"] / avg_volume
        else:
            features["volume_ratio"] = 1.0
    else:
        features["volume_ratio"] = 1.0
    
    # Volatility
    features["atr_normalized"] = current_bar.get("atr", 0.001) / current_bar["close"]
    
    return features


def extract_smc_structure_features(
    df: pd.DataFrame,
    idx: int,
    swing_highs: List[int],
    swing_lows: List[int],
    bos_events: List[BosEvent],
    choch_events: List[ChochEvent]
) -> Dict[str, float]:
    """Extract SMC structure features."""
    features = {}
    
    lookback = 50
    min_idx = max(0, idx - lookback)
    
    # Swing features
    recent_swing_highs = [s for s in swing_highs if min_idx <= s < idx]
    recent_swing_lows = [s for s in swing_lows if min_idx <= s < idx]
    
    features["bars_since_swing_high"] = df.iloc[idx].get("bars_since_swing_high", 999)
    features["bars_since_swing_low"] = df.iloc[idx].get("bars_since_swing_low", 999)
    features["swing_density"] = (len(recent_swing_highs) + len(recent_swing_lows)) / lookback
    
    # BOS features
    recent_bos = [b for b in bos_events if min_idx <= b.index < idx]
    bullish_bos = [b for b in recent_bos if b.direction == "BULLISH"]
    bearish_bos = [b for b in recent_bos if b.direction == "BEARISH"]
    
    features["bos_count_total"] = len(recent_bos)
    features["bos_count_bullish"] = len(bullish_bos)
    features["bos_count_bearish"] = len(bearish_bos)
    features["bos_bias"] = (len(bullish_bos) - len(bearish_bos)) / max(1, len(recent_bos))
    
    if recent_bos:
        last_bos = max(recent_bos, key=lambda x: x.index)
        features["bars_since_last_bos"] = idx - last_bos.index
        features["last_bos_bullish"] = 1.0 if last_bos.direction == "BULLISH" else 0.0
    else:
        features["bars_since_last_bos"] = 999
        features["last_bos_bullish"] = 0.0
    
    # CHoCH features
    recent_choch = [c for c in choch_events if min_idx <= c.index < idx]
    
    features["choch_count"] = len(recent_choch)
    
    if recent_choch:
        last_choch = max(recent_choch, key=lambda x: x.index)
        features["bars_since_last_choch"] = idx - last_choch.index
        features["last_choch_strength"] = last_choch.confirmation_strength
        features["last_choch_bullish"] = 1.0 if last_choch.direction == "BULLISH" else 0.0
    else:
        features["bars_since_last_choch"] = 999
        features["last_choch_strength"] = 0.0
        features["last_choch_bullish"] = 0.0
    
    # Market structure trend
    ms_trend = df.iloc[idx].get("market_structure_trend", "NEUTRAL")
    features["ms_trend_bullish"] = 1.0 if ms_trend == "BULLISH" else 0.0
    features["ms_trend_bearish"] = 1.0 if ms_trend == "BEARISH" else 0.0
    
    return features


def extract_order_block_features(
    setup: SmcSetup,
    order_blocks: List[OrderBlock],
    current_price: float,
    atr: float
) -> Dict[str, float]:
    """Extract order block features."""
    features = {}
    
    # Setup's primary OB
    if setup.order_blocks:
        primary_ob = setup.order_blocks[0]
        features["ob_strength"] = primary_ob.strength
        features["ob_volume"] = primary_ob.volume
        
        ob_center = (primary_ob.top + primary_ob.bottom) / 2
        features["distance_to_ob"] = abs(current_price - ob_center) / atr if atr > 0 else 0
        features["ob_range"] = (primary_ob.top - primary_ob.bottom) / atr if atr > 0 else 0
        
        # Age of OB
        features["ob_age"] = setup.index - primary_ob.index
        
        # Position within OB
        if primary_ob.bottom <= current_price <= primary_ob.top:
            ob_position = (current_price - primary_ob.bottom) / (primary_ob.top - primary_ob.bottom)
            features["position_in_ob"] = ob_position
        else:
            features["position_in_ob"] = -1.0  # Outside OB
    else:
        features["ob_strength"] = 0.0
        features["ob_volume"] = 0.0
        features["distance_to_ob"] = 999.0
        features["ob_range"] = 0.0
        features["ob_age"] = 999
        features["position_in_ob"] = -1.0
    
    # Count nearby OBs
    valid_obs = [ob for ob in order_blocks if not ob.mitigated and ob.index < setup.index]
    nearby_obs = 0
    
    for ob in valid_obs:
        ob_center = (ob.top + ob.bottom) / 2
        distance = abs(current_price - ob_center)
        if atr > 0 and distance < 3.0 * atr:
            nearby_obs += 1
    
    features["nearby_ob_count"] = nearby_obs
    
    return features


def extract_liquidity_features(
    setup: SmcSetup,
    liquidity_sweeps: List[LiquiditySweep],
    current_price: float,
    atr: float
) -> Dict[str, float]:
    """Extract liquidity features."""
    features = {}
    
    lookback = 50
    min_idx = max(0, setup.index - lookback)
    
    # Recent sweeps
    recent_sweeps = [s for s in liquidity_sweeps if min_idx <= s.index < setup.index]
    bullish_sweeps = [s for s in recent_sweeps if s.direction == "BULLISH"]
    bearish_sweeps = [s for s in recent_sweeps if s.direction == "BEARISH"]
    
    features["sweep_count_total"] = len(recent_sweeps)
    features["sweep_count_bullish"] = len(bullish_sweeps)
    features["sweep_count_bearish"] = len(bearish_sweeps)
    
    # Setup's sweeps
    if setup.liquidity_sweeps:
        last_sweep = max(setup.liquidity_sweeps, key=lambda x: x.index)
        features["bars_since_sweep"] = setup.index - last_sweep.index
        features["sweep_reversal_confirmed"] = 1.0 if last_sweep.reversal_confirmed else 0.0
        features["sweep_direction_matches_setup"] = 1.0 if last_sweep.direction == setup.direction else 0.0
    else:
        features["bars_since_sweep"] = 999
        features["sweep_reversal_confirmed"] = 0.0
        features["sweep_direction_matches_setup"] = 0.0
    
    return features


def extract_session_features(current_bar: pd.Series) -> Dict[str, float]:
    """Extract session and time features."""
    features = {}
    
    # Session flags
    features["session_asia"] = current_bar.get("session_asia", 0)
    features["session_london"] = current_bar.get("session_london", 0)
    features["session_ny"] = current_bar.get("session_ny", 0)
    
    # Round number proximity
    features["near_round_number"] = current_bar.get("near_round_number", 0)
    features["round_number_distance"] = current_bar.get("round_number_distance", 999.0)
    
    return features


def extract_technical_features(df: pd.DataFrame, idx: int) -> Dict[str, float]:
    """Extract technical indicator features."""
    features = {}
    
    current_bar = df.iloc[idx]
    
    # Moving averages
    if "sma_20" in df.columns:
        features["price_vs_sma20"] = (current_bar["close"] - current_bar["sma_20"]) / current_bar["sma_20"]
    else:
        features["price_vs_sma20"] = 0.0
    
    if "sma_50" in df.columns:
        features["price_vs_sma50"] = (current_bar["close"] - current_bar["sma_50"]) / current_bar["sma_50"]
    else:
        features["price_vs_sma50"] = 0.0
    
    # EMA alignment
    if "ema_12" in df.columns and "ema_26" in df.columns:
        ema_12 = current_bar["ema_12"]
        ema_26 = current_bar["ema_26"]
        features["ema_bullish_alignment"] = 1.0 if ema_12 > ema_26 else 0.0
        features["ema_spread"] = (ema_12 - ema_26) / ema_26
    else:
        features["ema_bullish_alignment"] = 0.0
        features["ema_spread"] = 0.0
    
    # Momentum (simple price change)
    if idx >= 5:
        price_change_5 = (current_bar["close"] - df.iloc[idx-5]["close"]) / df.iloc[idx-5]["close"]
        features["momentum_5"] = price_change_5
    else:
        features["momentum_5"] = 0.0
    
    if idx >= 10:
        price_change_10 = (current_bar["close"] - df.iloc[idx-10]["close"]) / df.iloc[idx-10]["close"]
        features["momentum_10"] = price_change_10
    else:
        features["momentum_10"] = 0.0
    
    return features


def extract_setup_specific_features(setup: SmcSetup) -> Dict[str, float]:
    """Extract setup-specific features."""
    features = {}
    
    # Setup characteristics
    features["setup_long"] = 1.0 if setup.direction == "LONG" else 0.0
    features["confluence_score"] = setup.confluence_score
    features["setup_strength"] = setup.setup_strength
    features["risk_reward"] = setup.risk_reward
    features["round_number_proximity"] = setup.round_number_proximity
    
    # Setup context
    features["session_asia_setup"] = 1.0 if setup.session == "ASIA" else 0.0
    features["session_london_setup"] = 1.0 if setup.session == "LONDON" else 0.0
    features["session_ny_setup"] = 1.0 if setup.session == "NY" else 0.0
    
    features["ms_bullish_setup"] = 1.0 if setup.market_structure == "BULLISH" else 0.0
    features["ms_bearish_setup"] = 1.0 if setup.market_structure == "BEARISH" else 0.0
    
    return features


def extract_market_context_features(
    df: pd.DataFrame,
    idx: int,
    points_of_interest: List[PointOfInterest]
) -> Dict[str, float]:
    """Extract market context features."""
    features = {}
    
    current_bar = df.iloc[idx]
    current_price = current_bar["close"]
    atr = current_bar.get("atr", 0.001)
    
    # POI features
    valid_pois = [poi for poi in points_of_interest if poi.order_block.index < idx and not poi.order_block.mitigated]
    
    if valid_pois:
        # Find nearest POI
        nearest_poi = None
        min_distance = float('inf')
        
        for poi in valid_pois:
            ob_center = (poi.order_block.top + poi.order_block.bottom) / 2
            distance = abs(current_price - ob_center)
            if distance < min_distance:
                min_distance = distance
                nearest_poi = poi
        
        if nearest_poi:
            features["nearest_poi_confluence"] = nearest_poi.confluence_score
            features["nearest_poi_rank"] = nearest_poi.rank
            features["distance_to_nearest_poi"] = min_distance / atr if atr > 0 else 0
        else:
            features["nearest_poi_confluence"] = 0.0
            features["nearest_poi_rank"] = 999
            features["distance_to_nearest_poi"] = 999.0
    else:
        features["nearest_poi_confluence"] = 0.0
        features["nearest_poi_rank"] = 999
        features["distance_to_nearest_poi"] = 999.0
    
    # FVG features
    features["fvg_confluence_score"] = current_bar.get("fvg_confluence_score", 0.0)
    features["nearest_fvg_distance"] = current_bar.get("nearest_fvg_distance", 999.0)
    
    # Liquidity cluster features
    features["liquidity_cluster_score"] = current_bar.get("liquidity_cluster_score", 0.0)
    
    return features


def add_feature_interactions(X: pd.DataFrame) -> pd.DataFrame:
    """Add feature interactions and transformations."""
    X = X.copy()
    
    # Interaction features
    if "confluence_score" in X.columns and "setup_strength" in X.columns:
        X["confluence_x_strength"] = X["confluence_score"] * X["setup_strength"]
    
    if "ob_strength" in X.columns and "risk_reward" in X.columns:
        X["ob_strength_x_rr"] = X["ob_strength"] * X["risk_reward"]
    
    if "sweep_count_total" in X.columns and "bos_count_total" in X.columns:
        X["sweep_x_bos"] = X["sweep_count_total"] * X["bos_count_total"]
    
    # Ratios
    if "bos_count_bullish" in X.columns and "bos_count_total" in X.columns:
        X["bullish_bos_ratio"] = X["bos_count_bullish"] / (X["bos_count_total"] + 1e-8)
    
    # Transformations
    if "bars_since_last_bos" in X.columns:
        X["log_bars_since_bos"] = np.log1p(X["bars_since_last_bos"])
    
    if "distance_to_ob" in X.columns:
        X["inv_distance_to_ob"] = 1.0 / (X["distance_to_ob"] + 1e-8)
    
    return X


def get_feature_importance_groups() -> Dict[str, List[str]]:
    """Get feature groups for interpretability."""
    return {
        "price_action": [
            "body_range_ratio", "upper_wick_ratio", "lower_wick_ratio",
            "range_expansion", "volume_ratio", "atr_normalized"
        ],
        "smc_structure": [
            "bars_since_swing_high", "bars_since_swing_low", "swing_density",
            "bos_count_total", "bos_bias", "bars_since_last_bos",
            "choch_count", "bars_since_last_choch", "last_choch_strength"
        ],
        "order_blocks": [
            "ob_strength", "distance_to_ob", "ob_range", "ob_age",
            "position_in_ob", "nearby_ob_count"
        ],
        "liquidity": [
            "sweep_count_total", "bars_since_sweep", "sweep_reversal_confirmed",
            "liquidity_cluster_score"
        ],
        "session_time": [
            "session_asia", "session_london", "session_ny",
            "near_round_number", "round_number_proximity"
        ],
        "technical": [
            "price_vs_sma20", "price_vs_sma50", "ema_bullish_alignment",
            "ema_spread", "momentum_5", "momentum_10"
        ],
        "setup_specific": [
            "confluence_score", "setup_strength", "risk_reward",
            "round_number_proximity"
        ]
    }