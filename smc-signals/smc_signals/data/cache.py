"""Data caching utilities for SMC Signals."""

from pathlib import Path
from typing import Optional

import pandas as pd
from smc_signals.config import get_settings
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def get_cache_path(symbol: str, interval: str) -> Path:
    """Get cache file path for symbol and interval.
    
    Args:
        symbol: Trading symbol (e.g., 'EURUSD=X')
        interval: Time interval (e.g., '15m')
        
    Returns:
        Path to cache file
    """
    settings = get_settings()
    data_dir = settings.get_data_dir()
    
    # Clean symbol name for filename
    clean_symbol = symbol.replace("=", "_").replace("/", "_")
    filename = f"{clean_symbol}_{interval}.parquet"
    
    return data_dir / filename


def save_to_cache(
    df: pd.DataFrame, 
    symbol: str, 
    interval: str,
    compression: str = "snappy"
) -> None:
    """Save dataframe to cache.
    
    Args:
        df: DataFrame to save
        symbol: Trading symbol
        interval: Time interval
        compression: Compression algorithm
    """
    cache_path = get_cache_path(symbol, interval)
    
    try:
        # Ensure directory exists
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save to parquet
        df.to_parquet(cache_path, compression=compression)
        logger.info(f"Saved {len(df)} rows to cache: {cache_path}")
        
    except Exception as e:
        logger.error(f"Failed to save cache for {symbol} {interval}: {e}")
        raise


def load_from_cache(symbol: str, interval: str) -> Optional[pd.DataFrame]:
    """Load dataframe from cache.
    
    Args:
        symbol: Trading symbol
        interval: Time interval
        
    Returns:
        Cached DataFrame or None if not found
    """
    cache_path = get_cache_path(symbol, interval)
    
    if not cache_path.exists():
        logger.debug(f"Cache not found: {cache_path}")
        return None
    
    try:
        df = pd.read_parquet(cache_path)
        logger.info(f"Loaded {len(df)} rows from cache: {cache_path}")
        return df
        
    except Exception as e:
        logger.error(f"Failed to load cache for {symbol} {interval}: {e}")
        return None


def get_cache_info(symbol: str, interval: str) -> dict:
    """Get information about cached data.
    
    Args:
        symbol: Trading symbol
        interval: Time interval
        
    Returns:
        Dictionary with cache information
    """
    cache_path = get_cache_path(symbol, interval)
    
    if not cache_path.exists():
        return {
            "exists": False,
            "path": str(cache_path),
            "size_bytes": 0,
            "start_date": None,
            "end_date": None,
            "row_count": 0,
        }
    
    try:
        # Get file stats
        stat = cache_path.stat()
        
        # Load data to get date range
        df = pd.read_parquet(cache_path)
        
        return {
            "exists": True,
            "path": str(cache_path),
            "size_bytes": stat.st_size,
            "start_date": df.index.min(),
            "end_date": df.index.max(),
            "row_count": len(df),
        }
        
    except Exception as e:
        logger.error(f"Failed to get cache info for {symbol} {interval}: {e}")
        return {
            "exists": True,
            "path": str(cache_path),
            "size_bytes": 0,
            "start_date": None,
            "end_date": None,
            "row_count": 0,
            "error": str(e),
        }


def clear_cache(symbol: Optional[str] = None, interval: Optional[str] = None) -> int:
    """Clear cached data.
    
    Args:
        symbol: Optional symbol to clear (all if None)
        interval: Optional interval to clear (all if None)
        
    Returns:
        Number of files removed
    """
    settings = get_settings()
    data_dir = settings.get_data_dir()
    
    if not data_dir.exists():
        return 0
    
    removed_count = 0
    
    for cache_file in data_dir.glob("*.parquet"):
        should_remove = True
        
        # Check symbol filter
        if symbol is not None:
            clean_symbol = symbol.replace("=", "_").replace("/", "_")
            if not cache_file.name.startswith(clean_symbol):
                should_remove = False
        
        # Check interval filter
        if interval is not None and should_remove:
            if not cache_file.name.endswith(f"_{interval}.parquet"):
                should_remove = False
        
        if should_remove:
            try:
                cache_file.unlink()
                removed_count += 1
                logger.info(f"Removed cache file: {cache_file}")
            except Exception as e:
                logger.error(f"Failed to remove cache file {cache_file}: {e}")
    
    return removed_count


def update_cache_incremental(
    df_new: pd.DataFrame,
    symbol: str,
    interval: str,
    max_overlap_hours: int = 24
) -> pd.DataFrame:
    """Update cache with new data, handling overlaps.
    
    Args:
        df_new: New data to add
        symbol: Trading symbol
        interval: Time interval
        max_overlap_hours: Maximum hours of overlap to allow
        
    Returns:
        Combined DataFrame with old and new data
    """
    # Load existing cache
    df_cached = load_from_cache(symbol, interval)
    
    if df_cached is None or df_cached.empty:
        # No existing cache, save new data
        save_to_cache(df_new, symbol, interval)
        return df_new
    
    # Check for overlap
    cached_end = df_cached.index.max()
    new_start = df_new.index.min()
    
    if new_start <= cached_end:
        # There's overlap, merge carefully
        overlap_threshold = cached_end - pd.Timedelta(hours=max_overlap_hours)
        
        # Keep all cached data before overlap threshold
        df_keep = df_cached[df_cached.index < overlap_threshold]
        
        # Use only new data from overlap threshold onwards
        df_append = df_new[df_new.index >= overlap_threshold]
        
        # Combine
        df_combined = pd.concat([df_keep, df_append]).sort_index()
        
        # Remove duplicates (keep last)
        df_combined = df_combined[~df_combined.index.duplicated(keep="last")]
        
    else:
        # No overlap, simple concatenation
        df_combined = pd.concat([df_cached, df_new]).sort_index()
    
    # Save updated cache
    save_to_cache(df_combined, symbol, interval)
    
    return df_combined