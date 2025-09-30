"""OHLCV data schema validation and normalization."""

from typing import List, Optional

import pandas as pd
import pytz
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


REQUIRED_COLUMNS = ["open", "high", "low", "close", "volume"]


def validate_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize OHLCV dataframe.
    
    Args:
        df: Raw OHLCV dataframe
        
    Returns:
        Validated and normalized dataframe
        
    Raises:
        ValueError: If required columns are missing or data is invalid
    """
    if df.empty:
        raise ValueError("DataFrame is empty")
    
    # Check required columns exist
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Ensure numeric types
    for col in REQUIRED_COLUMNS:
        if not pd.api.types.is_numeric_dtype(df[col]):
            try:
                df[col] = pd.to_numeric(df[col], errors="coerce")
            except Exception as e:
                raise ValueError(f"Cannot convert column {col} to numeric: {e}")
    
    # Check for NaN values
    if df[REQUIRED_COLUMNS].isnull().any().any():
        logger.warning("Found NaN values in OHLCV data, forward filling")
        df[REQUIRED_COLUMNS] = df[REQUIRED_COLUMNS].fillna(method="ffill")
    
    # Validate OHLC relationships
    invalid_bars = (
        (df["high"] < df["low"]) |
        (df["high"] < df["open"]) |
        (df["high"] < df["close"]) |
        (df["low"] > df["open"]) |
        (df["low"] > df["close"])
    )
    
    if invalid_bars.any():
        logger.warning(f"Found {invalid_bars.sum()} invalid OHLC bars, will fix")
        # Fix invalid bars
        df.loc[invalid_bars, "high"] = df.loc[invalid_bars, [
            "open", "high", "low", "close"
        ]].max(axis=1)
        df.loc[invalid_bars, "low"] = df.loc[invalid_bars, [
            "open", "high", "low", "close"
        ]].min(axis=1)
    
    # Ensure positive volume
    df["volume"] = df["volume"].abs()
    
    # Sort by timestamp
    df = df.sort_index()
    
    return df


def normalize_yfinance_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize yfinance data to standard format.
    
    Args:
        df: Raw yfinance dataframe
        
    Returns:
        Normalized dataframe with standard column names
    """
    df = df.copy()
    
    # Map yfinance column names to standard names
    column_mapping = {
        "Open": "open",
        "High": "high", 
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
        "Adj Close": "adj_close",
    }
    
    # Rename columns
    df = df.rename(columns=column_mapping)
    
    # Use Close if Adj Close doesn't exist
    if "close" not in df.columns and "adj_close" in df.columns:
        df["close"] = df["adj_close"]
    
    # Ensure we have required columns
    df = validate_ohlcv(df)
    
    return df


def ensure_timezone_aware(
    df: pd.DataFrame, 
    default_tz: str = "UTC"
) -> pd.DataFrame:
    """Ensure dataframe index is timezone-aware.
    
    Args:
        df: DataFrame with datetime index
        default_tz: Default timezone if none specified
        
    Returns:
        DataFrame with timezone-aware index
    """
    df = df.copy()
    
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("DataFrame index must be DatetimeIndex")
    
    if df.index.tz is None:
        logger.info(f"Localizing timezone-naive index to {default_tz}")
        df.index = df.index.tz_localize(default_tz)
    
    return df


def resample_ohlcv(
    df: pd.DataFrame, 
    timeframe: str,
    label: str = "right",
    closed: str = "right"
) -> pd.DataFrame:
    """Resample OHLCV data to different timeframe.
    
    Args:
        df: OHLCV dataframe
        timeframe: Target timeframe (e.g., '1H', '4H', '1D')
        label: Which bin edge label to use
        closed: Which side of bin interval is closed
        
    Returns:
        Resampled OHLCV dataframe
    """
    if df.empty:
        return df
    
    resampler = df.resample(timeframe, label=label, closed=closed)
    
    ohlcv_dict = {
        "open": "first",
        "high": "max", 
        "low": "min",
        "close": "last",
        "volume": "sum",
    }
    
    result = pd.DataFrame()
    for col, agg_func in ohlcv_dict.items():
        if col in df.columns:
            result[col] = getattr(resampler[col], agg_func)()
    
    # Drop rows where all OHLC values are NaN
    result = result.dropna(subset=["open", "high", "low", "close"], how="all")
    
    return validate_ohlcv(result)


def add_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add basic technical indicators to OHLCV data.
    
    Args:
        df: OHLCV dataframe
        
    Returns:
        DataFrame with technical indicators added
    """
    df = df.copy()
    
    # ATR (Average True Range)
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift(1)).abs()
    low_close = (df["low"] - df["close"].shift(1)).abs()
    
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df["atr"] = true_range.rolling(window=14).mean()
    
    # Simple moving averages
    df["sma_20"] = df["close"].rolling(window=20).mean()
    df["sma_50"] = df["close"].rolling(window=50).mean()
    
    # Exponential moving averages
    df["ema_12"] = df["close"].ewm(span=12).mean()
    df["ema_26"] = df["close"].ewm(span=26).mean()
    
    # Price range and body ratios
    df["range"] = df["high"] - df["low"]
    df["body"] = (df["close"] - df["open"]).abs()
    df["upper_wick"] = df["high"] - df[["open", "close"]].max(axis=1)
    df["lower_wick"] = df[["open", "close"]].min(axis=1) - df["low"]
    
    # Ratios (avoid division by zero)
    df["body_range_ratio"] = df["body"] / (df["range"] + 1e-8)
    df["upper_wick_ratio"] = df["upper_wick"] / (df["range"] + 1e-8)
    df["lower_wick_ratio"] = df["lower_wick"] / (df["range"] + 1e-8)
    
    return df