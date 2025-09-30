"""Order Block detection and mitigation tracking."""

from dataclasses import dataclass
from typing import List, Optional

import pandas as pd
from smc_signals.smc.bos import BosEvent
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class OrderBlock:
    """Order Block structure."""
    
    index: int
    direction: str  # 'BULLISH' or 'BEARISH'
    top: float
    bottom: float
    bos_trigger_idx: int
    volume: float
    strength: float  # 0.0 to 1.0
    mitigated: bool = False
    mitigation_idx: Optional[int] = None
    

def find_order_blocks(
    df: pd.DataFrame,
    bos_events: List[BosEvent],
    swing_highs: List[int],
    swing_lows: List[int],
    lookback_candles: int = 20
) -> List[OrderBlock]:
    """Find order blocks based on BOS events.
    
    Args:
        df: OHLCV DataFrame
        bos_events: List of BOS events
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        lookback_candles: Maximum candles to look back for OB
        
    Returns:
        List of order blocks
    """
    order_blocks = []
    
    for bos in bos_events:
        # Find the last opposite candle before the BOS
        ob = find_last_opposite_candle(df, bos, lookback_candles)
        
        if ob is not None:
            # Calculate order block strength
            strength = calculate_ob_strength(df, ob, bos, swing_highs, swing_lows)
            ob.strength = strength
            
            order_blocks.append(ob)
            logger.debug(f"Found {ob.direction} OB at index {ob.index} (strength: {strength:.2f})")
    
    logger.info(f"Found {len(order_blocks)} order blocks")
    return order_blocks


def find_last_opposite_candle(
    df: pd.DataFrame,
    bos: BosEvent,
    lookback_candles: int
) -> Optional[OrderBlock]:
    """Find the last opposite colored candle before BOS displacement.
    
    Args:
        df: OHLCV DataFrame
        bos: BOS event
        lookback_candles: Maximum candles to look back
        
    Returns:
        Order block or None if not found
    """
    start_idx = max(0, bos.index - lookback_candles)
    
    # Look backwards from BOS index
    for i in range(bos.index - 1, start_idx - 1, -1):
        candle = df.iloc[i]
        
        if bos.direction == "BULLISH":
            # Look for last bearish candle before bullish displacement
            if candle["close"] < candle["open"]:  # Bearish candle
                return OrderBlock(
                    index=i,
                    direction="BULLISH",  # This becomes a bullish OB
                    top=candle["high"],
                    bottom=candle["low"],
                    bos_trigger_idx=bos.index,
                    volume=candle.get("volume", 0),
                    strength=0.0  # Will be calculated later
                )
        
        elif bos.direction == "BEARISH":
            # Look for last bullish candle before bearish displacement
            if candle["close"] > candle["open"]:  # Bullish candle
                return OrderBlock(
                    index=i,
                    direction="BEARISH",  # This becomes a bearish OB
                    top=candle["high"],
                    bottom=candle["low"],
                    bos_trigger_idx=bos.index,
                    volume=candle.get("volume", 0),
                    strength=0.0  # Will be calculated later
                )
    
    return None


def calculate_ob_strength(
    df: pd.DataFrame,
    ob: OrderBlock,
    bos: BosEvent,
    swing_highs: List[int],
    swing_lows: List[int]
) -> float:
    """Calculate order block strength score.
    
    Args:
        df: OHLCV DataFrame
        ob: Order block
        bos: Associated BOS event
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        
    Returns:
        Strength score from 0.0 to 1.0
    """
    strength = 0.0
    max_score = 5.0
    
    # 1. Volume strength
    if ob.volume > 0:
        try:
            avg_volume = df.iloc[max(0, ob.index-20):ob.index]["volume"].mean()
            if avg_volume > 0:
                volume_ratio = ob.volume / avg_volume
                strength += min(1.0, volume_ratio / 2.0)  # Max 1.0 for 2x average volume
        except:
            pass
    
    # 2. Displacement strength (BOS price move)
    try:
        displacement = abs(bos.break_price - bos.broken_level)
        atr = df.iloc[bos.index].get("atr", 0)
        
        if atr > 0:
            displacement_ratio = displacement / atr
            strength += min(1.0, displacement_ratio / 3.0)  # Max 1.0 for 3+ ATR moves
    except:
        pass
    
    # 3. Distance from swing level
    if ob.direction == "BULLISH":
        relevant_swings = [idx for idx in swing_lows if idx <= ob.index]
        if relevant_swings:
            nearest_swing_idx = max(relevant_swings)
            swing_level = df.iloc[nearest_swing_idx]["low"]
            distance = abs(ob.bottom - swing_level)
            
            # Closer to swing = stronger
            if distance < (ob.top - ob.bottom) * 2:  # Within 2x OB range
                strength += 1.0
    
    elif ob.direction == "BEARISH":
        relevant_swings = [idx for idx in swing_highs if idx <= ob.index]
        if relevant_swings:
            nearest_swing_idx = max(relevant_swings)
            swing_level = df.iloc[nearest_swing_idx]["high"]
            distance = abs(ob.top - swing_level)
            
            # Closer to swing = stronger
            if distance < (ob.top - ob.bottom) * 2:  # Within 2x OB range
                strength += 1.0
    
    # 4. Candle size relative to recent range
    try:
        ob_range = ob.top - ob.bottom
        recent_ranges = df.iloc[max(0, ob.index-10):ob.index]["range"].mean()
        
        if recent_ranges > 0:
            range_ratio = ob_range / recent_ranges
            if range_ratio > 1.5:  # Larger than average candle
                strength += 1.0
    except:
        pass
    
    # 5. Time since formation (fresher = stronger)
    bars_since_formation = bos.index - ob.index
    if bars_since_formation <= 5:
        strength += 1.0
    elif bars_since_formation <= 10:
        strength += 0.5
    
    # Normalize to 0-1 range
    return min(1.0, strength / max_score)


def check_ob_mitigation(
    df: pd.DataFrame,
    order_blocks: List[OrderBlock],
    mitigation_threshold: float = 0.5
) -> List[OrderBlock]:
    """Check for order block mitigation.
    
    Args:
        df: OHLCV DataFrame
        order_blocks: List of order blocks to check
        mitigation_threshold: Fraction of OB that must be penetrated
        
    Returns:
        Updated list of order blocks with mitigation status
    """
    for ob in order_blocks:
        if ob.mitigated:
            continue
        
        ob_range = ob.top - ob.bottom
        mitigation_level = 0
        
        if ob.direction == "BULLISH":
            # Check for bearish mitigation (price going back into OB from above)
            mitigation_level = ob.top - (ob_range * mitigation_threshold)
        elif ob.direction == "BEARISH":
            # Check for bullish mitigation (price going back into OB from below)
            mitigation_level = ob.bottom + (ob_range * mitigation_threshold)
        
        # Check all bars after OB formation
        for i in range(ob.bos_trigger_idx + 1, len(df)):
            candle = df.iloc[i]
            
            if ob.direction == "BULLISH":
                # Check if price came back down into the OB
                if candle["low"] <= mitigation_level:
                    ob.mitigated = True
                    ob.mitigation_idx = i
                    logger.debug(f"Bullish OB at {ob.index} mitigated at {i}")
                    break
            
            elif ob.direction == "BEARISH":
                # Check if price came back up into the OB
                if candle["high"] >= mitigation_level:
                    ob.mitigated = True
                    ob.mitigation_idx = i
                    logger.debug(f"Bearish OB at {ob.index} mitigated at {i}")
                    break
    
    return order_blocks


def get_valid_order_blocks(
    order_blocks: List[OrderBlock],
    current_idx: int,
    max_age_bars: int = 100,
    min_strength: float = 0.3
) -> List[OrderBlock]:
    """Get valid (non-mitigated, recent, strong) order blocks.
    
    Args:
        order_blocks: List of all order blocks
        current_idx: Current bar index
        max_age_bars: Maximum age in bars
        min_strength: Minimum strength threshold
        
    Returns:
        List of valid order blocks
    """
    valid_obs = []
    
    for ob in order_blocks:
        # Skip if mitigated
        if ob.mitigated:
            continue
        
        # Skip if too old
        age = current_idx - ob.index
        if age > max_age_bars:
            continue
        
        # Skip if too weak
        if ob.strength < min_strength:
            continue
        
        # Skip if in the future
        if ob.index >= current_idx:
            continue
        
        valid_obs.append(ob)
    
    return valid_obs


def get_nearest_ob(
    order_blocks: List[OrderBlock],
    current_price: float,
    direction: str,
    max_distance_atr: float = 5.0,
    current_atr: float = 0.001
) -> Optional[OrderBlock]:
    """Get nearest valid order block in specified direction.
    
    Args:
        order_blocks: List of valid order blocks
        current_price: Current market price
        direction: Direction to look ('ABOVE' or 'BELOW')
        max_distance_atr: Maximum distance in ATR units
        current_atr: Current ATR value
        
    Returns:
        Nearest order block or None
    """
    candidates = []
    
    for ob in order_blocks:
        ob_center = (ob.top + ob.bottom) / 2
        distance = abs(current_price - ob_center)
        
        # Check direction
        if direction == "ABOVE" and ob_center <= current_price:
            continue
        elif direction == "BELOW" and ob_center >= current_price:
            continue
        
        # Check distance
        if current_atr > 0 and distance > max_distance_atr * current_atr:
            continue
        
        candidates.append((ob, distance))
    
    if not candidates:
        return None
    
    # Return nearest one
    return min(candidates, key=lambda x: x[1])[0]


def add_ob_features(df: pd.DataFrame, order_blocks: List[OrderBlock]) -> pd.DataFrame:
    """Add order block features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        order_blocks: List of order blocks
        
    Returns:
        DataFrame with OB features added
    """
    df = df.copy()
    
    # Initialize OB columns
    df["ob_bullish"] = 0
    df["ob_bearish"] = 0
    df["nearest_bullish_ob_distance"] = None
    df["nearest_bearish_ob_distance"] = None
    df["ob_confluence_score"] = 0.0
    
    # Mark order block formations
    for ob in order_blocks:
        if ob.direction == "BULLISH":
            df.iloc[ob.index, df.columns.get_loc("ob_bullish")] = 1
        else:
            df.iloc[ob.index, df.columns.get_loc("ob_bearish")] = 1
    
    # Calculate features for each bar
    for i in range(len(df)):
        current_price = df.iloc[i]["close"]
        current_atr = df.iloc[i].get("atr", 0.001)
        
        # Get valid OBs at this point
        valid_obs = get_valid_order_blocks(order_blocks, i)
        
        # Find nearest OBs
        nearest_bull_ob = get_nearest_ob(valid_obs, current_price, "BELOW", 10.0, current_atr)
        nearest_bear_ob = get_nearest_ob(valid_obs, current_price, "ABOVE", 10.0, current_atr)
        
        # Calculate distances
        if nearest_bull_ob:
            distance = abs(current_price - (nearest_bull_ob.top + nearest_bull_ob.bottom) / 2)
            if current_atr > 0:
                distance_atr = distance / current_atr
                df.iloc[i, df.columns.get_loc("nearest_bullish_ob_distance")] = distance_atr
        
        if nearest_bear_ob:
            distance = abs(current_price - (nearest_bear_ob.top + nearest_bear_ob.bottom) / 2)
            if current_atr > 0:
                distance_atr = distance / current_atr
                df.iloc[i, df.columns.get_loc("nearest_bearish_ob_distance")] = distance_atr
        
        # Calculate confluence score (multiple OBs nearby)
        confluence = 0.0
        for ob in valid_obs:
            ob_center = (ob.top + ob.bottom) / 2
            distance = abs(current_price - ob_center)
            
            if current_atr > 0 and distance < 3.0 * current_atr:
                confluence += ob.strength
        
        df.iloc[i, df.columns.get_loc("ob_confluence_score")] = min(1.0, confluence)
    
    return df