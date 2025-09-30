"""Change of Character (CHoCH) detection."""

from dataclasses import dataclass
from typing import List

import pandas as pd
from smc_signals.smc.bos import BosEvent, get_market_structure_trend
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ChochEvent:
    """Change of Character event."""
    
    index: int
    direction: str  # 'BULLISH' or 'BEARISH'
    previous_trend: str
    new_trend: str
    triggering_bos_idx: int
    confirmation_strength: float  # 0.0 to 1.0


def detect_choch(
    df: pd.DataFrame,
    bos_events: List[BosEvent],
    swing_highs: List[int],
    swing_lows: List[int],
    min_trend_bars: int = 10
) -> List[ChochEvent]:
    """Detect Change of Character events.
    
    Args:
        df: OHLCV DataFrame
        bos_events: List of BOS events
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        min_trend_bars: Minimum bars for trend establishment
        
    Returns:
        List of CHoCH events
    """
    choch_events = []
    
    if len(bos_events) < 2:
        logger.info("Not enough BOS events for CHoCH detection")
        return choch_events
    
    current_trend = "NEUTRAL"
    trend_start_idx = 0
    
    for i, bos in enumerate(bos_events):
        # Get market structure trend at this point
        ms_trend = get_market_structure_trend(bos_events, bos.index + 1)
        
        # Check if trend has changed significantly
        if current_trend != "NEUTRAL" and ms_trend != current_trend:
            # Ensure minimum trend duration
            trend_duration = bos.index - trend_start_idx
            
            if trend_duration >= min_trend_bars:
                # Calculate confirmation strength based on multiple factors
                strength = calculate_choch_strength(
                    df, bos_events, swing_highs, swing_lows, i, current_trend, ms_trend
                )
                
                choch_event = ChochEvent(
                    index=bos.index,
                    direction=ms_trend,
                    previous_trend=current_trend,
                    new_trend=ms_trend,
                    triggering_bos_idx=bos.index,
                    confirmation_strength=strength
                )
                
                choch_events.append(choch_event)
                logger.debug(f"CHoCH detected at index {bos.index}: {current_trend} -> {ms_trend}")
                
                # Update current trend
                current_trend = ms_trend
                trend_start_idx = bos.index
        elif current_trend == "NEUTRAL":
            # Initial trend establishment
            current_trend = ms_trend
            trend_start_idx = bos.index
    
    logger.info(f"Detected {len(choch_events)} CHoCH events")
    return choch_events


def calculate_choch_strength(
    df: pd.DataFrame,
    bos_events: List[BosEvent],
    swing_highs: List[int],
    swing_lows: List[int],
    bos_idx: int,
    old_trend: str,
    new_trend: str
) -> float:
    """Calculate CHoCH confirmation strength.
    
    Args:
        df: OHLCV DataFrame
        bos_events: List of BOS events
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        bos_idx: Index of triggering BOS in bos_events list
        old_trend: Previous trend direction
        new_trend: New trend direction
        
    Returns:
        Strength score from 0.0 to 1.0
    """
    strength = 0.0
    max_score = 5.0  # Maximum possible score
    
    current_bos = bos_events[bos_idx]
    
    # 1. Volume confirmation (if available)
    if "volume" in df.columns:
        try:
            recent_volume = df.iloc[max(0, current_bos.index-10):current_bos.index+1]["volume"].mean()
            bos_volume = df.iloc[current_bos.index]["volume"]
            
            if recent_volume > 0 and bos_volume > recent_volume * 1.2:
                strength += 1.0
        except:
            pass
    
    # 2. Price action strength
    try:
        price_move = abs(current_bos.break_price - current_bos.broken_level)
        atr = df.iloc[current_bos.index].get("atr", 0)
        
        if atr > 0:
            atr_ratio = price_move / atr
            strength += min(1.0, atr_ratio / 2.0)  # Max 1.0 for 2+ ATR moves
    except:
        pass
    
    # 3. Multiple BOS in same direction
    recent_bos = bos_events[max(0, bos_idx-3):bos_idx+1]
    same_direction_count = sum(1 for bos in recent_bos if bos.direction == new_trend)
    
    if same_direction_count >= 2:
        strength += 1.0
    
    # 4. Swing structure alignment
    if new_trend == "BULLISH":
        # Check for higher lows pattern
        recent_lows = [idx for idx in swing_lows if idx < current_bos.index][-3:]
        if len(recent_lows) >= 2:
            higher_lows = all(
                df.iloc[recent_lows[i]]["low"] > df.iloc[recent_lows[i-1]]["low"]
                for i in range(1, len(recent_lows))
            )
            if higher_lows:
                strength += 1.0
    
    elif new_trend == "BEARISH":
        # Check for lower highs pattern
        recent_highs = [idx for idx in swing_highs if idx < current_bos.index][-3:]
        if len(recent_highs) >= 2:
            lower_highs = all(
                df.iloc[recent_highs[i]]["high"] < df.iloc[recent_highs[i-1]]["high"]
                for i in range(1, len(recent_highs))
            )
            if lower_highs:
                strength += 1.0
    
    # 5. Trend momentum
    try:
        # Check EMA alignment if available
        if "ema_12" in df.columns and "ema_26" in df.columns:
            ema_12 = df.iloc[current_bos.index]["ema_12"]
            ema_26 = df.iloc[current_bos.index]["ema_26"]
            
            if new_trend == "BULLISH" and ema_12 > ema_26:
                strength += 1.0
            elif new_trend == "BEARISH" and ema_12 < ema_26:
                strength += 1.0
    except:
        pass
    
    # Normalize to 0-1 range
    return min(1.0, strength / max_score)


def get_last_choch_before(
    choch_events: List[ChochEvent],
    current_idx: int,
    direction: str | None = None
) -> ChochEvent | None:
    """Get the last CHoCH event before current index.
    
    Args:
        choch_events: List of CHoCH events
        current_idx: Current bar index
        direction: Optional direction filter
        
    Returns:
        Last CHoCH event or None if not found
    """
    valid_choch = [
        choch for choch in choch_events 
        if choch.index < current_idx and (direction is None or choch.direction == direction)
    ]
    
    if not valid_choch:
        return None
    
    return max(valid_choch, key=lambda x: x.index)


def add_choch_features(df: pd.DataFrame, choch_events: List[ChochEvent]) -> pd.DataFrame:
    """Add CHoCH-related features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        choch_events: List of CHoCH events
        
    Returns:
        DataFrame with CHoCH features added
    """
    df = df.copy()
    
    # Initialize CHoCH columns
    df["choch_bullish"] = 0
    df["choch_bearish"] = 0
    df["bars_since_last_choch"] = None
    df["last_choch_direction"] = None
    df["last_choch_strength"] = None
    df["character_trend"] = "NEUTRAL"
    
    # Mark CHoCH events
    for choch in choch_events:
        if choch.direction == "BULLISH":
            df.iloc[choch.index, df.columns.get_loc("choch_bullish")] = 1
        else:
            df.iloc[choch.index, df.columns.get_loc("choch_bearish")] = 1
    
    # Calculate features for each bar
    last_choch_idx = None
    last_choch_direction = None
    last_choch_strength = None
    current_character = "NEUTRAL"
    
    for i in range(len(df)):
        # Update last CHoCH if we hit one
        current_choch = [choch for choch in choch_events if choch.index == i]
        if current_choch:
            last_choch_idx = i
            last_choch_direction = current_choch[0].direction
            last_choch_strength = current_choch[0].confirmation_strength
            current_character = current_choch[0].new_trend
        
        # Set features
        if last_choch_idx is not None:
            df.iloc[i, df.columns.get_loc("bars_since_last_choch")] = i - last_choch_idx
            df.iloc[i, df.columns.get_loc("last_choch_direction")] = last_choch_direction
            df.iloc[i, df.columns.get_loc("last_choch_strength")] = last_choch_strength
        
        df.iloc[i, df.columns.get_loc("character_trend")] = current_character
    
    return df


def validate_choch_sequence(
    choch_events: List[ChochEvent],
    bos_events: List[BosEvent]
) -> List[ChochEvent]:
    """Validate CHoCH sequence for logical consistency.
    
    Args:
        choch_events: List of CHoCH events
        bos_events: List of BOS events
        
    Returns:
        Validated list of CHoCH events
    """
    if not choch_events:
        return choch_events
    
    validated_events = []
    
    for choch in choch_events:
        # Ensure there's a corresponding BOS that triggered this CHoCH
        triggering_bos = None
        for bos in bos_events:
            if bos.index == choch.triggering_bos_idx:
                triggering_bos = bos
                break
        
        if triggering_bos is None:
            logger.warning(f"CHoCH at {choch.index} has no corresponding BOS, skipping")
            continue
        
        # Ensure direction consistency
        if triggering_bos.direction != choch.direction:
            logger.warning(f"CHoCH direction mismatch at {choch.index}, skipping")
            continue
        
        validated_events.append(choch)
    
    logger.info(f"Validated {len(validated_events)} of {len(choch_events)} CHoCH events")
    return validated_events