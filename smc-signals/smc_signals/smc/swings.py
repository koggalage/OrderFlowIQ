"""Swing detection using fractal patterns."""

from typing import List, Tuple

import numpy as np
import pandas as pd
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def find_swings(
    df: pd.DataFrame,
    k: int = 3,
    min_swing_size: float = 0.0
) -> Tuple[List[int], List[int]]:
    """Find swing highs and lows using fractal patterns.
    
    Args:
        df: OHLCV DataFrame
        k: Number of bars on each side for fractal validation
        min_swing_size: Minimum swing size in price units
        
    Returns:
        Tuple of (swing_high_indices, swing_low_indices)
    """
    if len(df) < 2 * k + 1:
        logger.warning(f"Not enough data for swing detection (need {2*k+1}, got {len(df)})")
        return [], []
    
    highs = df["high"].values
    lows = df["low"].values
    
    swing_highs = []
    swing_lows = []
    
    # Find swing highs
    for i in range(k, len(highs) - k):
        current_high = highs[i]
        
        # Check if current bar is higher than k bars on each side
        is_swing_high = True
        for j in range(i - k, i + k + 1):
            if j != i and highs[j] >= current_high:
                is_swing_high = False
                break
        
        if is_swing_high:
            # Check minimum swing size if required
            if min_swing_size > 0:
                prev_swing_low = None
                for prev_idx in reversed(swing_lows):
                    if prev_idx < i:
                        prev_swing_low = lows[prev_idx]
                        break
                
                if prev_swing_low is not None:
                    swing_size = current_high - prev_swing_low
                    if swing_size < min_swing_size:
                        continue
            
            swing_highs.append(i)
    
    # Find swing lows
    for i in range(k, len(lows) - k):
        current_low = lows[i]
        
        # Check if current bar is lower than k bars on each side
        is_swing_low = True
        for j in range(i - k, i + k + 1):
            if j != i and lows[j] <= current_low:
                is_swing_low = False
                break
        
        if is_swing_low:
            # Check minimum swing size if required
            if min_swing_size > 0:
                prev_swing_high = None
                for prev_idx in reversed(swing_highs):
                    if prev_idx < i:
                        prev_swing_high = highs[prev_idx]
                        break
                
                if prev_swing_high is not None:
                    swing_size = prev_swing_high - current_low
                    if swing_size < min_swing_size:
                        continue
            
            swing_lows.append(i)
    
    logger.info(f"Found {len(swing_highs)} swing highs and {len(swing_lows)} swing lows")
    return swing_highs, swing_lows


def get_recent_swings(
    swing_highs: List[int],
    swing_lows: List[int],
    current_idx: int,
    max_lookback: int = 100
) -> Tuple[List[int], List[int]]:
    """Get recent swings within lookback period.
    
    Args:
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices  
        current_idx: Current bar index
        max_lookback: Maximum bars to look back
        
    Returns:
        Tuple of (recent_swing_highs, recent_swing_lows)
    """
    min_idx = max(0, current_idx - max_lookback)
    
    recent_highs = [idx for idx in swing_highs if min_idx <= idx < current_idx]
    recent_lows = [idx for idx in swing_lows if min_idx <= idx < current_idx]
    
    return recent_highs, recent_lows


def get_last_swing_before(
    swing_indices: List[int],
    current_idx: int
) -> int | None:
    """Get the last swing before current index.
    
    Args:
        swing_indices: List of swing indices
        current_idx: Current bar index
        
    Returns:
        Last swing index or None if not found
    """
    valid_swings = [idx for idx in swing_indices if idx < current_idx]
    
    if not valid_swings:
        return None
    
    return max(valid_swings)


def get_swing_trend(
    df: pd.DataFrame,
    swing_highs: List[int],
    swing_lows: List[int],
    current_idx: int,
    lookback_swings: int = 3
) -> str:
    """Determine trend based on swing sequence.
    
    Args:
        df: OHLCV DataFrame
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        current_idx: Current bar index
        lookback_swings: Number of swings to analyze
        
    Returns:
        Trend direction ('BULLISH', 'BEARISH', or 'SIDEWAYS')
    """
    # Get recent swings before current index
    recent_highs = [idx for idx in swing_highs if idx < current_idx][-lookback_swings:]
    recent_lows = [idx for idx in swing_lows if idx < current_idx][-lookback_swings:]
    
    if len(recent_highs) < 2 or len(recent_lows) < 2:
        return "SIDEWAYS"
    
    # Check for higher highs and higher lows (bullish)
    hh_count = 0
    for i in range(1, len(recent_highs)):
        if df.iloc[recent_highs[i]]["high"] > df.iloc[recent_highs[i-1]]["high"]:
            hh_count += 1
    
    hl_count = 0
    for i in range(1, len(recent_lows)):
        if df.iloc[recent_lows[i]]["low"] > df.iloc[recent_lows[i-1]]["low"]:
            hl_count += 1
    
    # Check for lower highs and lower lows (bearish)
    lh_count = 0
    for i in range(1, len(recent_highs)):
        if df.iloc[recent_highs[i]]["high"] < df.iloc[recent_highs[i-1]]["high"]:
            lh_count += 1
    
    ll_count = 0
    for i in range(1, len(recent_lows)):
        if df.iloc[recent_lows[i]]["low"] < df.iloc[recent_lows[i-1]]["low"]:
            ll_count += 1
    
    # Determine trend
    bullish_signals = hh_count + hl_count
    bearish_signals = lh_count + ll_count
    
    if bullish_signals > bearish_signals:
        return "BULLISH"
    elif bearish_signals > bullish_signals:
        return "BEARISH"
    else:
        return "SIDEWAYS"


def add_swing_features(
    df: pd.DataFrame,
    swing_highs: List[int],
    swing_lows: List[int]
) -> pd.DataFrame:
    """Add swing-related features to DataFrame.
    
    Args:
        df: OHLCV DataFrame
        swing_highs: List of swing high indices
        swing_lows: List of swing low indices
        
    Returns:
        DataFrame with swing features added
    """
    df = df.copy()
    
    # Initialize swing columns
    df["is_swing_high"] = 0
    df["is_swing_low"] = 0
    df["bars_since_swing_high"] = np.nan
    df["bars_since_swing_low"] = np.nan
    df["last_swing_high_price"] = np.nan
    df["last_swing_low_price"] = np.nan
    
    # Mark swing points
    df.iloc[swing_highs, df.columns.get_loc("is_swing_high")] = 1
    df.iloc[swing_lows, df.columns.get_loc("is_swing_low")] = 1
    
    # Calculate bars since last swing and prices
    last_high_idx = None
    last_low_idx = None
    last_high_price = None
    last_low_price = None
    
    for i in range(len(df)):
        # Update last swing high
        if i in swing_highs:
            last_high_idx = i
            last_high_price = df.iloc[i]["high"]
        
        # Update last swing low
        if i in swing_lows:
            last_low_idx = i
            last_low_price = df.iloc[i]["low"]
        
        # Set bars since last swing
        if last_high_idx is not None:
            df.iloc[i, df.columns.get_loc("bars_since_swing_high")] = i - last_high_idx
            df.iloc[i, df.columns.get_loc("last_swing_high_price")] = last_high_price
        
        if last_low_idx is not None:
            df.iloc[i, df.columns.get_loc("bars_since_swing_low")] = i - last_low_idx
            df.iloc[i, df.columns.get_loc("last_swing_low_price")] = last_low_price
    
    return df