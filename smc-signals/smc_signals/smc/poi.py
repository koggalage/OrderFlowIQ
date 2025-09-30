"""Points of Interest (POI) scoring and ranking."""

from dataclasses import dataclass
from typing import Dict, List

import pandas as pd
from smc_signals.smc.ob import OrderBlock
from smc_signals.smc.liquidity import LiquidityLevel
from smc_signals.utils.timezones import get_session_extremes
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class PointOfInterest:
    """Point of Interest structure."""
    
    order_block: OrderBlock
    confluence_score: float
    confluence_factors: Dict[str, float]
    rank: int = 0


def rank_pois(
    order_blocks: List[OrderBlock],
    df: pd.DataFrame,
    liquidity_levels: List[LiquidityLevel],
    confluence_weights: Dict[str, float] | None = None
) -> List[PointOfInterest]:
    """Rank Points of Interest based on confluence factors.
    
    Args:
        order_blocks: List of order blocks
        df: OHLCV DataFrame with session and technical features
        liquidity_levels: List of liquidity levels
        confluence_weights: Custom weights for confluence factors
        
    Returns:
        List of ranked POIs
    """
    if confluence_weights is None:
        confluence_weights = get_default_confluence_weights()
    
    pois = []
    
    for ob in order_blocks:
        if ob.mitigated:
            continue
        
        # Calculate confluence factors
        factors = calculate_confluence_factors(
            ob, df, liquidity_levels
        )
        
        # Calculate weighted confluence score
        confluence_score = calculate_weighted_score(factors, confluence_weights)
        
        poi = PointOfInterest(
            order_block=ob,
            confluence_score=confluence_score,
            confluence_factors=factors
        )
        
        pois.append(poi)
    
    # Sort by confluence score (highest first)
    pois.sort(key=lambda x: x.confluence_score, reverse=True)
    
    # Assign ranks
    for i, poi in enumerate(pois):
        poi.rank = i + 1
    
    logger.info(f"Ranked {len(pois)} Points of Interest")
    return pois


def get_default_confluence_weights() -> Dict[str, float]:
    """Get default weights for confluence factors.
    
    Returns:
        Dictionary of confluence factor weights
    """
    return {
        "round_number": 0.20,
        "session_high_low": 0.25,
        "liquidity_level": 0.20,
        "fvg_confluence": 0.15,
        "ob_strength": 0.15,
        "time_proximity": 0.05,
    }


def calculate_confluence_factors(
    ob: OrderBlock,
    df: pd.DataFrame,
    liquidity_levels: List[LiquidityLevel]
) -> Dict[str, float]:
    """Calculate confluence factors for an order block.
    
    Args:
        ob: Order block
        df: OHLCV DataFrame
        liquidity_levels: List of liquidity levels
        
    Returns:
        Dictionary of confluence factor scores (0.0 to 1.0)
    """
    factors = {}
    
    ob_center = (ob.top + ob.bottom) / 2
    ob_bar = df.iloc[ob.index]
    atr = ob_bar.get("atr", 0.001)
    
    # 1. Round number proximity
    factors["round_number"] = calculate_round_number_factor(ob_center)
    
    # 2. Session high/low proximity
    factors["session_high_low"] = calculate_session_factor(
        ob, df, atr
    )
    
    # 3. Liquidity level confluence
    factors["liquidity_level"] = calculate_liquidity_factor(
        ob, liquidity_levels, atr
    )
    
    # 4. FVG confluence (if available in features)
    factors["fvg_confluence"] = ob_bar.get("fvg_confluence_score", 0.0)
    
    # 5. Order block strength
    factors["ob_strength"] = ob.strength
    
    # 6. Time proximity (recency)
    factors["time_proximity"] = calculate_time_factor(ob, len(df))
    
    return factors


def calculate_round_number_factor(price: float) -> float:
    """Calculate round number confluence factor.
    
    Args:
        price: Price level to check
        
    Returns:
        Score from 0.0 to 1.0
    """
    # Check different round number levels
    round_scores = []
    
    # Check major round numbers (e.g., 1.2000, 1.2100)
    major_round = round(price, 1)
    major_distance = abs(price - major_round)
    major_score = max(0.0, 1.0 - (major_distance / 0.01))  # Within 100 pips
    round_scores.append(major_score)
    
    # Check 50-level round numbers (e.g., 1.2050, 1.2150)
    fifty_level = round(price * 20) / 20  # Round to nearest 0.005
    fifty_distance = abs(price - fifty_level)
    fifty_score = max(0.0, 1.0 - (fifty_distance / 0.005))  # Within 50 pips
    round_scores.append(fifty_score * 0.7)  # Slightly less weight
    
    # Check psychological levels (00, 20, 50, 80)
    price_str = f"{price:.5f}"
    if "." in price_str:
        decimal_part = price_str.split(".")[1]
        if len(decimal_part) >= 4:
            last_two = int(decimal_part[3:5])
            if last_two in [0, 20, 50, 80]:
                round_scores.append(0.5)
    
    return max(round_scores) if round_scores else 0.0


def calculate_session_factor(
    ob: OrderBlock,
    df: pd.DataFrame,
    atr: float
) -> float:
    """Calculate session high/low confluence factor.
    
    Args:
        ob: Order block
        df: OHLCV DataFrame
        atr: Average True Range
        
    Returns:
        Score from 0.0 to 1.0
    """
    if atr <= 0:
        return 0.0
    
    ob_center = (ob.top + ob.bottom) / 2
    max_score = 0.0
    
    # Check proximity to recent session extremes
    for session in ["asia", "london", "ny"]:
        try:
            session_high, session_low = get_session_extremes(df, session, 5)
            
            # Check distance to session high
            high_distance = abs(ob_center - session_high)
            high_score = max(0.0, 1.0 - (high_distance / (2.0 * atr)))
            
            # Check distance to session low
            low_distance = abs(ob_center - session_low)
            low_score = max(0.0, 1.0 - (low_distance / (2.0 * atr)))
            
            session_score = max(high_score, low_score)
            max_score = max(max_score, session_score)
            
        except Exception:
            continue
    
    return max_score


def calculate_liquidity_factor(
    ob: OrderBlock,
    liquidity_levels: List[LiquidityLevel],
    atr: float
) -> float:
    """Calculate liquidity level confluence factor.
    
    Args:
        ob: Order block
        liquidity_levels: List of liquidity levels
        atr: Average True Range
        
    Returns:
        Score from 0.0 to 1.0
    """
    if not liquidity_levels or atr <= 0:
        return 0.0
    
    ob_center = (ob.top + ob.bottom) / 2
    max_score = 0.0
    
    for level in liquidity_levels:
        if level.swept:
            continue
        
        distance = abs(ob_center - level.price)
        proximity_score = max(0.0, 1.0 - (distance / (1.5 * atr)))
        
        # Weight by liquidity strength
        strength_factor = min(1.0, level.strength / 5.0)
        level_score = proximity_score * strength_factor
        
        max_score = max(max_score, level_score)
    
    return max_score


def calculate_time_factor(ob: OrderBlock, current_length: int) -> float:
    """Calculate time proximity factor (recency).
    
    Args:
        ob: Order block
        current_length: Current DataFrame length
        
    Returns:
        Score from 0.0 to 1.0
    """
    max_age_bars = 100
    age = current_length - ob.index
    
    if age <= 0:
        return 1.0
    elif age >= max_age_bars:
        return 0.0
    else:
        return 1.0 - (age / max_age_bars)


def calculate_weighted_score(
    factors: Dict[str, float],
    weights: Dict[str, float]
) -> float:
    """Calculate weighted confluence score.
    
    Args:
        factors: Dictionary of factor scores
        weights: Dictionary of factor weights
        
    Returns:
        Weighted score from 0.0 to 1.0
    """
    total_score = 0.0
    total_weight = 0.0
    
    for factor_name, weight in weights.items():
        if factor_name in factors:
            total_score += factors[factor_name] * weight
            total_weight += weight
    
    if total_weight == 0:
        return 0.0
    
    return total_score / total_weight


def filter_pois_by_score(
    pois: List[PointOfInterest],
    min_score: float = 0.5,
    max_count: int = 10
) -> List[PointOfInterest]:
    """Filter POIs by minimum score and maximum count.
    
    Args:
        pois: List of POIs
        min_score: Minimum confluence score
        max_count: Maximum number of POIs to return
        
    Returns:
        Filtered list of POIs
    """
    # Filter by minimum score
    filtered_pois = [poi for poi in pois if poi.confluence_score >= min_score]
    
    # Limit to maximum count
    filtered_pois = filtered_pois[:max_count]
    
    return filtered_pois


def get_poi_summary(poi: PointOfInterest) -> Dict[str, any]:
    """Get summary information for a POI.
    
    Args:
        poi: Point of Interest
        
    Returns:
        Summary dictionary
    """
    ob = poi.order_block
    
    return {
        "rank": poi.rank,
        "direction": ob.direction,
        "price_range": f"{ob.bottom:.5f} - {ob.top:.5f}",
        "confluence_score": round(poi.confluence_score, 3),
        "ob_strength": round(ob.strength, 3),
        "volume": ob.volume,
        "age_bars": f"Bar {ob.index}",
        "confluence_breakdown": {
            factor: round(score, 3) 
            for factor, score in poi.confluence_factors.items()
        }
    }


def add_poi_features(df: pd.DataFrame, pois: List[PointOfInterest]) -> pd.DataFrame:
    """Add POI-related features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        pois: List of Points of Interest
        
    Returns:
        DataFrame with POI features added
    """
    df = df.copy()
    
    # Initialize POI columns
    df["poi_confluence_score"] = 0.0
    df["nearest_poi_distance"] = None
    df["poi_rank"] = None
    
    # Calculate features for each bar
    for i in range(len(df)):
        current_price = df.iloc[i]["close"]
        current_atr = df.iloc[i].get("atr", 0.001)
        
        # Get POIs that exist at this point
        available_pois = [poi for poi in pois if poi.order_block.index <= i and not poi.order_block.mitigated]
        
        if not available_pois:
            continue
        
        # Find nearest POI
        distances = []
        for poi in available_pois:
            ob_center = (poi.order_block.top + poi.order_block.bottom) / 2
            distance = abs(current_price - ob_center)
            distances.append((distance, poi))
        
        if distances:
            nearest_distance, nearest_poi = min(distances, key=lambda x: x[0])
            
            # Set features
            df.iloc[i, df.columns.get_loc("poi_confluence_score")] = nearest_poi.confluence_score
            df.iloc[i, df.columns.get_loc("poi_rank")] = nearest_poi.rank
            
            if current_atr > 0:
                distance_atr = nearest_distance / current_atr
                df.iloc[i, df.columns.get_loc("nearest_poi_distance")] = distance_atr
    
    return df