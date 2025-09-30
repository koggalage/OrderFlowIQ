"""Timezone utilities for market sessions."""

from datetime import datetime, time
from typing import Dict, Tuple

import pandas as pd
import pytz
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def get_market_sessions() -> Dict[str, Dict[str, time]]:
    """Get market session times in UTC.
    
    Returns:
        Dictionary mapping session names to start/end times
    """
    return {
        "ASIA": {"start": time(22, 0), "end": time(7, 0)},  # 10PM-7AM UTC
        "LONDON": {"start": time(7, 0), "end": time(16, 0)},  # 7AM-4PM UTC  
        "NY": {"start": time(13, 0), "end": time(22, 0)},  # 1PM-10PM UTC
    }


def get_session_for_timestamp(dt: pd.Timestamp) -> str:
    """Get market session for a given timestamp.
    
    Args:
        dt: Timezone-aware timestamp
        
    Returns:
        Session name (ASIA, LONDON, NY, or NONE)
    """
    # Convert to UTC
    if dt.tz is None:
        logger.warning(f"Timestamp {dt} is timezone-naive, assuming UTC")
        utc_dt = dt
    else:
        utc_dt = dt.tz_convert(pytz.UTC)
    
    sessions = get_market_sessions()
    current_time = utc_dt.time()
    
    # Check each session
    for session_name, times in sessions.items():
        start_time = times["start"]
        end_time = times["end"]
        
        if session_name == "ASIA":
            # Asia session spans midnight UTC
            if current_time >= start_time or current_time < end_time:
                return session_name
        else:
            # London and NY sessions are within same day
            if start_time <= current_time < end_time:
                return session_name
    
    return "NONE"


def add_session_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add session features to OHLCV dataframe.
    
    Args:
        df: OHLCV dataframe with timezone-aware index
        
    Returns:
        DataFrame with session columns added
    """
    df = df.copy()
    
    # Get session for each timestamp
    sessions = [get_session_for_timestamp(ts) for ts in df.index]
    
    # One-hot encode sessions
    df["session_asia"] = [1 if s == "ASIA" else 0 for s in sessions]
    df["session_london"] = [1 if s == "LONDON" else 0 for s in sessions]
    df["session_ny"] = [1 if s == "NY" else 0 for s in sessions]
    
    return df


def convert_to_timezone(df: pd.DataFrame, target_tz: str) -> pd.DataFrame:
    """Convert dataframe index to target timezone.
    
    Args:
        df: DataFrame with timezone-aware index
        target_tz: Target timezone string (e.g., 'Asia/Singapore')
        
    Returns:
        DataFrame with converted timezone
    """
    df = df.copy()
    
    if df.index.tz is None:
        logger.warning("DataFrame index is timezone-naive, assuming UTC")
        df.index = df.index.tz_localize("UTC")
    
    df.index = df.index.tz_convert(target_tz)
    return df


def get_session_extremes(
    df: pd.DataFrame, 
    session: str, 
    lookback_days: int = 5
) -> Tuple[float, float]:
    """Get session high/low extremes for confluence analysis.
    
    Args:
        df: OHLCV dataframe with session features
        session: Session name (asia, london, ny)
        lookback_days: Number of days to look back
        
    Returns:
        Tuple of (session_high, session_low)
    """
    session_col = f"session_{session.lower()}"
    
    if session_col not in df.columns:
        df = add_session_features(df)
    
    # Filter to recent sessions
    recent_data = df.tail(lookback_days * 96)  # Approx bars per day for 15m
    session_data = recent_data[recent_data[session_col] == 1]
    
    if len(session_data) == 0:
        return df["high"].max(), df["low"].min()
    
    session_high = session_data["high"].max()
    session_low = session_data["low"].min()
    
    return session_high, session_low