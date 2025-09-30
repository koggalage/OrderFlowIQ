"""Break of Structure (BOS) detection."""

from dataclasses import dataclass
from typing import List

import pandas as pd
from smc_signals.smc.swings import get_last_swing_before
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class BosEvent:
    """Break of Structure event."""
    
    index: int
    direction: str  # 'BULLISH' or 'BEARISH'
    broken_swing_idx: int
    broken_level: float
    break_price: float
    confirmation_method: str  # 'CLOSE' or 'WICK'


def detect_bos(
    df: pd.DataFrame,
    swing_highs: List[int],
    swing_lows: List[int],
    use_close: bool = True,
    padding: float = 0.0
) -> List[BosEvent]:
    """Detect Break of Structure events.
    
    Args:
        df: OHLCV DataFrame
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        use_close: Use close price for confirmation (vs wick)
        padding: Additional padding for break confirmation (in price units)
        
    Returns:
        List of BOS events
    """
    bos_events = []
    
    # Track the last significant swing levels
    last_significant_high_idx = None
    last_significant_low_idx = None
    
    for i in range(len(df)):
        current_bar = df.iloc[i]
        
        # Update significant swings if we hit a new swing
        if i in swing_highs:
            last_significant_high_idx = i
        
        if i in swing_lows:
            last_significant_low_idx = i
        
        # Skip if we don't have both high and low references
        if last_significant_high_idx is None or last_significant_low_idx is None:
            continue
        
        # Check for bullish BOS (breaking above recent swing high)
        if last_significant_high_idx is not None:
            broken_level = df.iloc[last_significant_high_idx]["high"]
            break_price = current_bar["close"] if use_close else current_bar["high"]
            
            if break_price > broken_level + padding:
                # Confirm we haven't already recorded this BOS
                already_recorded = any(
                    bos.direction == "BULLISH" and 
                    bos.broken_swing_idx == last_significant_high_idx and
                    bos.index > last_significant_high_idx
                    for bos in bos_events
                )
                
                if not already_recorded:
                    bos_event = BosEvent(
                        index=i,
                        direction="BULLISH",
                        broken_swing_idx=last_significant_high_idx,
                        broken_level=broken_level,
                        break_price=break_price,
                        confirmation_method="CLOSE" if use_close else "WICK"
                    )
                    bos_events.append(bos_event)
                    logger.debug(f"Bullish BOS at index {i}, broke {broken_level:.5f}")
        
        # Check for bearish BOS (breaking below recent swing low)
        if last_significant_low_idx is not None:
            broken_level = df.iloc[last_significant_low_idx]["low"]
            break_price = current_bar["close"] if use_close else current_bar["low"]
            
            if break_price < broken_level - padding:
                # Confirm we haven't already recorded this BOS
                already_recorded = any(
                    bos.direction == "BEARISH" and 
                    bos.broken_swing_idx == last_significant_low_idx and
                    bos.index > last_significant_low_idx
                    for bos in bos_events
                )
                
                if not already_recorded:
                    bos_event = BosEvent(
                        index=i,
                        direction="BEARISH",
                        broken_swing_idx=last_significant_low_idx,
                        broken_level=broken_level,
                        break_price=break_price,
                        confirmation_method="CLOSE" if use_close else "WICK"
                    )
                    bos_events.append(bos_event)
                    logger.debug(f"Bearish BOS at index {i}, broke {broken_level:.5f}")
    
    logger.info(f"Detected {len(bos_events)} BOS events")
    return bos_events


def get_market_structure_trend(
    bos_events: List[BosEvent],
    current_idx: int,
    lookback_bos: int = 3
) -> str:
    """Determine market structure trend based on recent BOS events.
    
    Args:
        bos_events: List of BOS events
        current_idx: Current bar index
        lookback_bos: Number of recent BOS events to consider
        
    Returns:
        Market structure trend ('BULLISH', 'BEARISH', or 'NEUTRAL')
    """
    # Get recent BOS events before current index
    recent_bos = [
        bos for bos in bos_events 
        if bos.index < current_idx
    ][-lookback_bos:]
    
    if not recent_bos:
        return "NEUTRAL"
    
    # Count bullish vs bearish BOS
    bullish_count = sum(1 for bos in recent_bos if bos.direction == "BULLISH")
    bearish_count = sum(1 for bos in recent_bos if bos.direction == "BEARISH")
    
    if bullish_count > bearish_count:
        return "BULLISH"
    elif bearish_count > bullish_count:
        return "BEARISH"
    else:
        return "NEUTRAL"


def get_last_bos_before(
    bos_events: List[BosEvent],
    current_idx: int,
    direction: str | None = None
) -> BosEvent | None:
    """Get the last BOS event before current index.
    
    Args:
        bos_events: List of BOS events
        current_idx: Current bar index
        direction: Optional direction filter ('BULLISH' or 'BEARISH')
        
    Returns:
        Last BOS event or None if not found
    """
    valid_bos = [
        bos for bos in bos_events 
        if bos.index < current_idx and (direction is None or bos.direction == direction)
    ]
    
    if not valid_bos:
        return None
    
    return max(valid_bos, key=lambda x: x.index)


def add_bos_features(df: pd.DataFrame, bos_events: List[BosEvent]) -> pd.DataFrame:
    """Add BOS-related features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        bos_events: List of BOS events
        
    Returns:
        DataFrame with BOS features added
    """
    df = df.copy()
    
    # Initialize BOS columns
    df["bos_bullish"] = 0
    df["bos_bearish"] = 0
    df["bars_since_last_bos"] = None
    df["last_bos_direction"] = None
    df["market_structure_trend"] = "NEUTRAL"
    
    # Mark BOS events
    for bos in bos_events:
        if bos.direction == "BULLISH":
            df.iloc[bos.index, df.columns.get_loc("bos_bullish")] = 1
        else:
            df.iloc[bos.index, df.columns.get_loc("bos_bearish")] = 1
    
    # Calculate features for each bar
    last_bos_idx = None
    last_bos_direction = None
    
    for i in range(len(df)):
        # Update last BOS if we hit one
        current_bos = [bos for bos in bos_events if bos.index == i]
        if current_bos:
            last_bos_idx = i
            last_bos_direction = current_bos[0].direction
        
        # Set features
        if last_bos_idx is not None:
            df.iloc[i, df.columns.get_loc("bars_since_last_bos")] = i - last_bos_idx
            df.iloc[i, df.columns.get_loc("last_bos_direction")] = last_bos_direction
        
        # Set market structure trend
        ms_trend = get_market_structure_trend(bos_events, i)
        df.iloc[i, df.columns.get_loc("market_structure_trend")] = ms_trend
    
    return df


def filter_significant_bos(
    bos_events: List[BosEvent],
    df: pd.DataFrame,
    min_bars_between: int = 5,
    min_price_move_atr: float = 0.5
) -> List[BosEvent]:
    """Filter BOS events to keep only significant ones.
    
    Args:
        bos_events: List of BOS events
        df: OHLCV DataFrame
        min_bars_between: Minimum bars between BOS events
        min_price_move_atr: Minimum price move in ATR units
        
    Returns:
        Filtered list of significant BOS events
    """
    if not bos_events:
        return []
    
    significant_bos = []
    last_bos_idx = None
    
    for bos in sorted(bos_events, key=lambda x: x.index):
        # Check minimum bars between BOS
        if last_bos_idx is not None and bos.index - last_bos_idx < min_bars_between:
            continue
        
        # Check minimum price move
        if min_price_move_atr > 0 and "atr" in df.columns:
            atr_at_bos = df.iloc[bos.index]["atr"]
            if pd.notna(atr_at_bos) and atr_at_bos > 0:
                price_move = abs(bos.break_price - bos.broken_level)
                if price_move < min_price_move_atr * atr_at_bos:
                    continue
        
        significant_bos.append(bos)
        last_bos_idx = bos.index
    
    logger.info(f"Filtered {len(bos_events)} BOS to {len(significant_bos)} significant ones")
    return significant_bos