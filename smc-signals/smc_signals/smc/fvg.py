"""Fair Value Gap (FVG) detection."""

from dataclasses import dataclass
from typing import List

import pandas as pd
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FairValueGap:
    """Fair Value Gap structure."""
    
    index: int
    direction: str  # 'BULLISH' or 'BEARISH'
    top: float
    bottom: float
    gap_size: float
    filled: bool = False
    fill_idx: int | None = None
    fill_percentage: float = 0.0


def find_fvgs(
    df: pd.DataFrame,
    join_consecutive: bool = True,
    min_gap_atr: float = 0.1
) -> List[FairValueGap]:
    """Find Fair Value Gaps in price data.
    
    Args:
        df: OHLCV DataFrame
        join_consecutive: Join consecutive FVGs in same direction
        min_gap_atr: Minimum gap size as fraction of ATR
        
    Returns:
        List of Fair Value Gaps
    """
    fvgs = []
    
    if len(df) < 3:
        return fvgs
    
    for i in range(1, len(df) - 1):
        prev_bar = df.iloc[i - 1]
        current_bar = df.iloc[i]
        next_bar = df.iloc[i + 1]
        
        # Check for bullish FVG
        # Gap between previous low and next high
        if prev_bar["low"] > next_bar["high"]:
            gap_top = prev_bar["low"]
            gap_bottom = next_bar["high"]
            gap_size = gap_top - gap_bottom
            
            # Check minimum gap size
            atr = current_bar.get("atr", 0)
            if atr > 0 and gap_size < min_gap_atr * atr:
                continue
            
            fvg = FairValueGap(
                index=i,
                direction="BULLISH",
                top=gap_top,
                bottom=gap_bottom,
                gap_size=gap_size
            )
            fvgs.append(fvg)
        
        # Check for bearish FVG
        # Gap between previous high and next low
        elif prev_bar["high"] < next_bar["low"]:
            gap_top = next_bar["low"]
            gap_bottom = prev_bar["high"]
            gap_size = gap_top - gap_bottom
            
            # Check minimum gap size
            atr = current_bar.get("atr", 0)
            if atr > 0 and gap_size < min_gap_atr * atr:
                continue
            
            fvg = FairValueGap(
                index=i,
                direction="BEARISH",
                top=gap_top,
                bottom=gap_bottom,
                gap_size=gap_size
            )
            fvgs.append(fvg)
    
    # Join consecutive FVGs if requested
    if join_consecutive:
        fvgs = join_consecutive_fvgs(fvgs)
    
    logger.info(f"Found {len(fvgs)} Fair Value Gaps")
    return fvgs


def join_consecutive_fvgs(fvgs: List[FairValueGap]) -> List[FairValueGap]:
    """Join consecutive FVGs in the same direction.
    
    Args:
        fvgs: List of Fair Value Gaps
        
    Returns:
        List with consecutive FVGs joined
    """
    if len(fvgs) <= 1:
        return fvgs
    
    joined_fvgs = []
    current_group = [fvgs[0]]
    
    for i in range(1, len(fvgs)):
        current_fvg = fvgs[i]
        last_fvg = current_group[-1]
        
        # Check if consecutive and same direction
        if (current_fvg.index == last_fvg.index + 2 and  # 2 bars apart (with 1 gap bar)
            current_fvg.direction == last_fvg.direction):
            
            # Join the FVGs
            current_group.append(current_fvg)
        else:
            # Finalize current group
            if len(current_group) > 1:
                joined_fvg = merge_fvg_group(current_group)
                joined_fvgs.append(joined_fvg)
            else:
                joined_fvgs.append(current_group[0])
            
            # Start new group
            current_group = [current_fvg]
    
    # Handle last group
    if len(current_group) > 1:
        joined_fvg = merge_fvg_group(current_group)
        joined_fvgs.append(joined_fvg)
    else:
        joined_fvgs.append(current_group[0])
    
    return joined_fvgs


def merge_fvg_group(fvg_group: List[FairValueGap]) -> FairValueGap:
    """Merge a group of consecutive FVGs.
    
    Args:
        fvg_group: List of FVGs to merge
        
    Returns:
        Merged FVG
    """
    if not fvg_group:
        raise ValueError("Empty FVG group")
    
    direction = fvg_group[0].direction
    
    # Calculate combined bounds
    if direction == "BULLISH":
        top = max(fvg.top for fvg in fvg_group)
        bottom = min(fvg.bottom for fvg in fvg_group)
    else:
        top = max(fvg.top for fvg in fvg_group)
        bottom = min(fvg.bottom for fvg in fvg_group)
    
    return FairValueGap(
        index=fvg_group[0].index,  # Use first FVG's index
        direction=direction,
        top=top,
        bottom=bottom,
        gap_size=top - bottom
    )


def check_fvg_fills(df: pd.DataFrame, fvgs: List[FairValueGap]) -> List[FairValueGap]:
    """Check for FVG fills and partial fills.
    
    Args:
        df: OHLCV DataFrame
        fvgs: List of Fair Value Gaps
        
    Returns:
        Updated list with fill information
    """
    for fvg in fvgs:
        if fvg.filled:
            continue
        
        # Check all bars after FVG formation
        for i in range(fvg.index + 1, len(df)):
            bar = df.iloc[i]
            
            # Calculate how much of the gap has been filled
            fill_percentage = calculate_fvg_fill_percentage(fvg, bar)
            fvg.fill_percentage = max(fvg.fill_percentage, fill_percentage)
            
            # Check if fully filled (50% threshold commonly used)
            if fill_percentage >= 0.5:
                fvg.filled = True
                fvg.fill_idx = i
                break
    
    return fvgs


def calculate_fvg_fill_percentage(fvg: FairValueGap, bar: pd.Series) -> float:
    """Calculate what percentage of FVG has been filled by a bar.
    
    Args:
        fvg: Fair Value Gap
        bar: OHLCV bar data
        
    Returns:
        Fill percentage (0.0 to 1.0)
    """
    gap_size = fvg.gap_size
    
    if gap_size <= 0:
        return 0.0
    
    if fvg.direction == "BULLISH":
        # For bullish FVG, check how far price came down into the gap
        if bar["low"] >= fvg.top:
            return 0.0  # No fill
        elif bar["low"] <= fvg.bottom:
            return 1.0  # Complete fill
        else:
            filled_amount = fvg.top - bar["low"]
            return filled_amount / gap_size
    
    else:  # BEARISH
        # For bearish FVG, check how far price came up into the gap
        if bar["high"] <= fvg.bottom:
            return 0.0  # No fill
        elif bar["high"] >= fvg.top:
            return 1.0  # Complete fill
        else:
            filled_amount = bar["high"] - fvg.bottom
            return filled_amount / gap_size


def get_unfilled_fvgs(
    fvgs: List[FairValueGap],
    current_idx: int,
    max_age_bars: int = 100
) -> List[FairValueGap]:
    """Get unfilled FVGs within age limit.
    
    Args:
        fvgs: List of Fair Value Gaps
        current_idx: Current bar index
        max_age_bars: Maximum age in bars
        
    Returns:
        List of unfilled FVGs
    """
    unfilled_fvgs = []
    
    for fvg in fvgs:
        # Skip if filled
        if fvg.filled:
            continue
        
        # Skip if too old
        age = current_idx - fvg.index
        if age > max_age_bars:
            continue
        
        # Skip if in the future
        if fvg.index >= current_idx:
            continue
        
        unfilled_fvgs.append(fvg)
    
    return unfilled_fvgs


def get_fvg_confluence_score(
    fvgs: List[FairValueGap],
    price: float,
    max_distance_atr: float = 2.0,
    atr: float = 0.001
) -> float:
    """Calculate FVG confluence score for a given price level.
    
    Args:
        fvgs: List of unfilled FVGs
        price: Price level to check
        max_distance_atr: Maximum distance in ATR units
        atr: Current ATR value
        
    Returns:
        Confluence score (0.0 to 1.0)
    """
    if not fvgs or atr <= 0:
        return 0.0
    
    confluence = 0.0
    max_distance = max_distance_atr * atr
    
    for fvg in fvgs:
        # Check if price is near the FVG
        gap_center = (fvg.top + fvg.bottom) / 2
        distance = abs(price - gap_center)
        
        if distance <= max_distance:
            # Weight by proximity and gap size
            proximity_weight = 1.0 - (distance / max_distance)
            size_weight = min(1.0, fvg.gap_size / atr)  # Larger gaps = more significant
            
            fvg_score = proximity_weight * size_weight * 0.5  # Max 0.5 per FVG
            confluence += fvg_score
    
    return min(1.0, confluence)


def add_fvg_features(df: pd.DataFrame, fvgs: List[FairValueGap]) -> pd.DataFrame:
    """Add FVG-related features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        fvgs: List of Fair Value Gaps
        
    Returns:
        DataFrame with FVG features added
    """
    df = df.copy()
    
    # Initialize FVG columns
    df["fvg_bullish"] = 0
    df["fvg_bearish"] = 0
    df["fvg_confluence_score"] = 0.0
    df["nearest_fvg_distance"] = None
    df["fvg_fill_percentage"] = 0.0
    
    # Mark FVG formations
    for fvg in fvgs:
        if fvg.direction == "BULLISH":
            df.iloc[fvg.index, df.columns.get_loc("fvg_bullish")] = 1
        else:
            df.iloc[fvg.index, df.columns.get_loc("fvg_bearish")] = 1
    
    # Calculate features for each bar
    for i in range(len(df)):
        current_price = df.iloc[i]["close"]
        current_atr = df.iloc[i].get("atr", 0.001)
        
        # Get unfilled FVGs at this point
        unfilled_fvgs = get_unfilled_fvgs(fvgs, i)
        
        # Calculate confluence score
        confluence = get_fvg_confluence_score(unfilled_fvgs, current_price, 2.0, current_atr)
        df.iloc[i, df.columns.get_loc("fvg_confluence_score")] = confluence
        
        # Find nearest FVG
        if unfilled_fvgs:
            distances = []
            for fvg in unfilled_fvgs:
                gap_center = (fvg.top + fvg.bottom) / 2
                distance = abs(current_price - gap_center)
                distances.append(distance)
            
            min_distance = min(distances)
            if current_atr > 0:
                distance_atr = min_distance / current_atr
                df.iloc[i, df.columns.get_loc("nearest_fvg_distance")] = distance_atr
        
        # Calculate current FVG fill percentage if inside any FVG
        max_fill = 0.0
        for fvg in unfilled_fvgs:
            if fvg.bottom <= current_price <= fvg.top:
                fill_pct = calculate_fvg_fill_percentage(fvg, df.iloc[i])
                max_fill = max(max_fill, fill_pct)
        
        df.iloc[i, df.columns.get_loc("fvg_fill_percentage")] = max_fill
    
    return df