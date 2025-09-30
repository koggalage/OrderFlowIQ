"""Liquidity detection - Equal highs/lows and sweeps."""

from dataclasses import dataclass
from typing import List, Tuple

import pandas as pd
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class LiquidityLevel:
    """Liquidity level structure."""
    
    price: float
    level_type: str  # 'HIGH' or 'LOW'
    indices: List[int]  # Bar indices that form this level
    strength: int  # Number of touches
    last_touch_idx: int
    swept: bool = False
    sweep_idx: int | None = None


@dataclass
class LiquiditySweep:
    """Liquidity sweep event."""
    
    index: int
    direction: str  # 'BULLISH' or 'BEARISH'
    swept_level: float
    sweep_price: float
    level_type: str  # 'HIGH' or 'LOW'
    liquidity_indices: List[int]
    reversal_confirmed: bool = False


def detect_equal_highs_lows(
    df: pd.DataFrame,
    tolerance: float = 0.0002,
    min_touches: int = 2,
    max_bars_between: int = 50
) -> List[LiquidityLevel]:
    """Detect equal highs and lows (liquidity levels).
    
    Args:
        df: OHLCV DataFrame
        tolerance: Price tolerance for "equal" levels (as fraction)
        min_touches: Minimum touches to form a level
        max_bars_between: Maximum bars between touches
        
    Returns:
        List of liquidity levels
    """
    liquidity_levels = []
    
    # Process highs
    high_levels = find_equal_levels(
        df["high"].values, 
        list(range(len(df))),
        tolerance, 
        min_touches, 
        max_bars_between,
        level_type="HIGH"
    )
    liquidity_levels.extend(high_levels)
    
    # Process lows
    low_levels = find_equal_levels(
        df["low"].values,
        list(range(len(df))),
        tolerance,
        min_touches,
        max_bars_between,
        level_type="LOW"
    )
    liquidity_levels.extend(low_levels)
    
    logger.info(f"Found {len(liquidity_levels)} liquidity levels")
    return liquidity_levels


def find_equal_levels(
    prices: list,
    indices: List[int],
    tolerance: float,
    min_touches: int,
    max_bars_between: int,
    level_type: str
) -> List[LiquidityLevel]:
    """Find equal price levels.
    
    Args:
        prices: Array of prices (highs or lows)
        indices: Corresponding bar indices
        tolerance: Price tolerance
        min_touches: Minimum touches
        max_bars_between: Maximum bars between touches
        level_type: 'HIGH' or 'LOW'
        
    Returns:
        List of liquidity levels
    """
    levels = []
    used_indices = set()
    
    for i, price in enumerate(prices):
        if i in used_indices:
            continue
        
        # Find all prices within tolerance
        level_indices = [i]
        level_prices = [price]
        
        for j in range(i + 1, len(prices)):
            if j in used_indices:
                continue
            
            # Check if within tolerance
            if abs(prices[j] - price) / price <= tolerance:
                # Check if within time distance
                if j - level_indices[-1] <= max_bars_between:
                    level_indices.append(j)
                    level_prices.append(prices[j])
        
        # Create level if enough touches
        if len(level_indices) >= min_touches:
            avg_price = sum(level_prices) / len(level_prices)
            
            level = LiquidityLevel(
                price=avg_price,
                level_type=level_type,
                indices=[indices[idx] for idx in level_indices],
                strength=len(level_indices),
                last_touch_idx=indices[level_indices[-1]]
            )
            
            levels.append(level)
            used_indices.update(level_indices)
    
    return levels


def detect_sweeps(
    df: pd.DataFrame,
    liquidity_levels: List[LiquidityLevel],
    reversal_bars: int = 3,
    min_reversal_size: float = 0.5
) -> List[LiquiditySweep]:
    """Detect liquidity sweeps with reversal confirmation.
    
    Args:
        df: OHLCV DataFrame
        liquidity_levels: List of liquidity levels
        reversal_bars: Bars to check for reversal after sweep
        min_reversal_size: Minimum reversal size in ATR
        
    Returns:
        List of liquidity sweeps
    """
    sweeps = []
    
    for level in liquidity_levels:
        if level.swept:
            continue
        
        # Look for sweeps after the last touch
        start_idx = level.last_touch_idx + 1
        
        for i in range(start_idx, len(df)):
            current_bar = df.iloc[i]
            swept = False
            sweep_price = 0.0
            
            if level.level_type == "HIGH":
                # Check for sweep above highs
                if current_bar["high"] > level.price:
                    swept = True
                    sweep_price = current_bar["high"]
                    direction = "BEARISH"  # Expect bearish reversal after high sweep
            
            elif level.level_type == "LOW":
                # Check for sweep below lows
                if current_bar["low"] < level.price:
                    swept = True
                    sweep_price = current_bar["low"]
                    direction = "BULLISH"  # Expect bullish reversal after low sweep
            
            if swept:
                # Mark level as swept
                level.swept = True
                level.sweep_idx = i
                
                # Check for reversal confirmation
                reversal_confirmed = check_reversal_after_sweep(
                    df, i, direction, reversal_bars, min_reversal_size
                )
                
                sweep = LiquiditySweep(
                    index=i,
                    direction=direction,
                    swept_level=level.price,
                    sweep_price=sweep_price,
                    level_type=level.level_type,
                    liquidity_indices=level.indices,
                    reversal_confirmed=reversal_confirmed
                )
                
                sweeps.append(sweep)
                logger.debug(f"Liquidity sweep at {i}: {level.level_type} {level.price:.5f}")
                break
    
    logger.info(f"Detected {len(sweeps)} liquidity sweeps")
    return sweeps


def check_reversal_after_sweep(
    df: pd.DataFrame,
    sweep_idx: int,
    expected_direction: str,
    reversal_bars: int,
    min_reversal_size: float
) -> bool:
    """Check for reversal confirmation after sweep.
    
    Args:
        df: OHLCV DataFrame
        sweep_idx: Index of sweep bar
        expected_direction: Expected reversal direction
        reversal_bars: Bars to check for reversal
        min_reversal_size: Minimum reversal size in ATR
        
    Returns:
        True if reversal confirmed
    """
    if sweep_idx + reversal_bars >= len(df):
        return False
    
    sweep_bar = df.iloc[sweep_idx]
    atr = sweep_bar.get("atr", 0)
    
    if atr <= 0:
        return False
    
    # Check subsequent bars for reversal
    for i in range(sweep_idx + 1, min(sweep_idx + reversal_bars + 1, len(df))):
        current_bar = df.iloc[i]
        
        if expected_direction == "BULLISH":
            # Check for bullish reversal (price moving up from sweep low)
            reversal_size = current_bar["high"] - sweep_bar["low"]
            if reversal_size >= min_reversal_size * atr:
                return True
        
        elif expected_direction == "BEARISH":
            # Check for bearish reversal (price moving down from sweep high)
            reversal_size = sweep_bar["high"] - current_bar["low"]
            if reversal_size >= min_reversal_size * atr:
                return True
    
    return False


def detect_round_numbers(
    price: float,
    round_levels: List[int] = [0, 50]
) -> Tuple[bool, float]:
    """Check proximity to round number levels.
    
    Args:
        price: Current price
        round_levels: Round number endings to check (e.g., [0, 50] for .000, .500)
        
    Returns:
        Tuple of (is_near_round, nearest_round_level)
    """
    # Extract the last 3 digits after decimal (for FX)
    price_str = f"{price:.5f}"
    if "." in price_str:
        decimal_part = price_str.split(".")[1]
        if len(decimal_part) >= 3:
            last_digits = int(decimal_part[2:5])  # Get digits 3-5 after decimal
            
            for round_level in round_levels:
                # Check if close to round level (within 5 pips)
                if abs(last_digits - round_level) <= 5:
                    # Calculate the actual round level price
                    integer_part = int(price)
                    first_two_decimals = int(decimal_part[:2])
                    round_price = integer_part + first_two_decimals / 100 + round_level / 100000
                    
                    return True, round_price
    
    return False, price


def add_liquidity_features(
    df: pd.DataFrame,
    liquidity_levels: List[LiquidityLevel],
    sweeps: List[LiquiditySweep]
) -> pd.DataFrame:
    """Add liquidity-related features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        liquidity_levels: List of liquidity levels
        sweeps: List of liquidity sweeps
        
    Returns:
        DataFrame with liquidity features added
    """
    df = df.copy()
    
    # Initialize liquidity columns
    df["equal_highs"] = 0
    df["equal_lows"] = 0
    df["liquidity_sweep_bullish"] = 0
    df["liquidity_sweep_bearish"] = 0
    df["near_round_number"] = 0
    df["round_number_distance"] = None
    df["liquidity_cluster_score"] = 0.0
    
    # Mark equal highs/lows
    for level in liquidity_levels:
        for idx in level.indices:
            if level.level_type == "HIGH":
                df.iloc[idx, df.columns.get_loc("equal_highs")] = level.strength
            else:
                df.iloc[idx, df.columns.get_loc("equal_lows")] = level.strength
    
    # Mark liquidity sweeps
    for sweep in sweeps:
        if sweep.direction == "BULLISH":
            df.iloc[sweep.index, df.columns.get_loc("liquidity_sweep_bullish")] = 1
        else:
            df.iloc[sweep.index, df.columns.get_loc("liquidity_sweep_bearish")] = 1
    
    # Calculate features for each bar
    for i in range(len(df)):
        current_price = df.iloc[i]["close"]
        
        # Check round number proximity
        is_near_round, round_price = detect_round_numbers(current_price)
        if is_near_round:
            df.iloc[i, df.columns.get_loc("near_round_number")] = 1
            distance = abs(current_price - round_price)
            df.iloc[i, df.columns.get_loc("round_number_distance")] = distance
        
        # Calculate liquidity cluster score
        cluster_score = 0.0
        
        # Score based on nearby liquidity levels
        for level in liquidity_levels:
            distance = abs(current_price - level.price)
            price_range = df.iloc[i].get("atr", 0.001)
            
            if distance < 2.0 * price_range:  # Within 2 ATR
                proximity_score = 1.0 - (distance / (2.0 * price_range))
                cluster_score += level.strength * proximity_score
        
        # Add round number contribution
        if is_near_round:
            cluster_score += 0.5
        
        df.iloc[i, df.columns.get_loc("liquidity_cluster_score")] = min(1.0, cluster_score / 10.0)
    
    return df


def get_recent_sweeps(
    sweeps: List[LiquiditySweep],
    current_idx: int,
    lookback_bars: int = 50
) -> List[LiquiditySweep]:
    """Get recent liquidity sweeps.
    
    Args:
        sweeps: List of all sweeps
        current_idx: Current bar index
        lookback_bars: Bars to look back
        
    Returns:
        List of recent sweeps
    """
    min_idx = max(0, current_idx - lookback_bars)
    
    recent_sweeps = [
        sweep for sweep in sweeps
        if min_idx <= sweep.index < current_idx
    ]
    
    return recent_sweeps