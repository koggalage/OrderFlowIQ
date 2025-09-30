"""Data fetching from yfinance with caching."""

from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import yfinance as yf
from smc_signals.config import get_settings
from smc_signals.data.cache import (
    get_cache_info,
    load_from_cache,
    update_cache_incremental,
)
from smc_signals.data.ohlcv_schema import (
    add_technical_indicators,
    ensure_timezone_aware,
    normalize_yfinance_data,
)
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def fetch_yfinance_data(
    symbol: str,
    interval: str,
    start_date: datetime,
    end_date: Optional[datetime] = None
) -> pd.DataFrame:
    """Fetch data from yfinance.
    
    Args:
        symbol: Trading symbol
        interval: yfinance interval string
        start_date: Start date for data
        end_date: End date for data (None for now)
        
    Returns:
        Normalized OHLCV DataFrame
        
    Raises:
        ValueError: If data fetch fails
    """
    try:
        ticker = yf.Ticker(symbol)
        
        # Download data
        logger.info(f"Fetching {symbol} {interval} from {start_date}")
        df = ticker.history(
            start=start_date,
            end=end_date,
            interval=interval,
            auto_adjust=False,
            prepost=False,
            repair=True
        )
        
        if df.empty:
            raise ValueError(f"No data returned for {symbol}")
        
        # Normalize data
        df = normalize_yfinance_data(df)
        df = ensure_timezone_aware(df)
        
        logger.info(f"Fetched {len(df)} bars for {symbol} {interval}")
        return df
        
    except Exception as e:
        logger.error(f"Failed to fetch data for {symbol}: {e}")
        raise ValueError(f"Data fetch failed: {e}")


def map_timeframe_to_yfinance(timeframe: str) -> str:
    """Map our timeframe format to yfinance interval.
    
    Args:
        timeframe: Our timeframe format (e.g., '15m', '1h')
        
    Returns:
        yfinance interval string
    """
    mapping = {
        "1m": "1m",
        "2m": "2m", 
        "5m": "5m",
        "15m": "15m",
        "30m": "30m",
        "1h": "1h",
        "2h": "2h",
        "4h": "4h",
        "1d": "1d",
        "1w": "1wk",
        "1M": "1mo",
    }
    
    if timeframe not in mapping:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    
    return mapping[timeframe]


def should_refresh_cache(
    cache_info: dict,
    max_age_hours: int = 1
) -> bool:
    """Check if cache should be refreshed.
    
    Args:
        cache_info: Cache information dictionary
        max_age_hours: Maximum age in hours before refresh
        
    Returns:
        True if cache should be refreshed
    """
    if not cache_info["exists"]:
        return True
    
    if cache_info["end_date"] is None:
        return True
    
    # Check if data is too old
    now = pd.Timestamp.now(tz="UTC")
    age = now - cache_info["end_date"]
    
    return age > pd.Timedelta(hours=max_age_hours)


def load_ohlcv(
    symbol: str,
    interval: str,
    lookback_days: int,
    force_refresh: bool = False
) -> pd.DataFrame:
    """Load OHLCV data with caching.
    
    Args:
        symbol: Trading symbol
        interval: Time interval
        lookback_days: Days of historical data
        force_refresh: Force refresh from source
        
    Returns:
        OHLCV DataFrame with technical indicators
    """
    # Check cache
    cache_info = get_cache_info(symbol, interval)
    needs_refresh = force_refresh or should_refresh_cache(cache_info)
    
    if not needs_refresh:
        # Load from cache
        df = load_from_cache(symbol, interval)
        if df is not None and not df.empty:
            # Filter to requested lookback
            cutoff_date = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=lookback_days)
            df_filtered = df[df.index >= cutoff_date]
            
            if not df_filtered.empty:
                logger.info(f"Using cached data for {symbol} {interval}")
                return add_technical_indicators(df_filtered)
    
    # Need to fetch new data
    try:
        # Map interval format
        yf_interval = map_timeframe_to_yfinance(interval)
        
        # Calculate start date with some buffer
        # Yahoo Finance API limits: 730 days for hourly data, 55 days for intraday
        if interval in ['15m', '5m', '1m']:
            max_days = 55
        else:
            # For hourly and daily data, respect Yahoo Finance 730-day limit
            max_days = min(lookback_days + 7, 725)  # Leave some buffer
        actual_lookback = min(lookback_days, max_days)
        start_date = datetime.now() - timedelta(days=actual_lookback)
        
        logger.info(f"Fetching {symbol} {interval} with {actual_lookback} days lookback")
        
        # Fetch data
        df_new = fetch_yfinance_data(symbol, yf_interval, start_date)
        
        if df_new.empty:
            # Try to use cached data if available
            if not cache_info["exists"]:
                raise ValueError(f"No data available for {symbol}")
            
            logger.warning(f"Fetch failed, using cached data for {symbol}")
            df = load_from_cache(symbol, interval)
            if df is None:
                raise ValueError(f"No cached data available for {symbol}")
        else:
            # Update cache
            df = update_cache_incremental(df_new, symbol, interval)
        
        # Filter to requested lookback
        cutoff_date = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=lookback_days)
        df_filtered = df[df.index >= cutoff_date]
        
        if df_filtered.empty:
            raise ValueError(f"No data in requested timeframe for {symbol}")
        
        # Add technical indicators
        df_result = add_technical_indicators(df_filtered)
        
        logger.info(f"Loaded {len(df_result)} bars for {symbol} {interval}")
        return df_result
        
    except Exception as e:
        logger.error(f"Failed to load data for {symbol}: {e}")
        
        # Last resort: try cached data
        if cache_info["exists"]:
            logger.warning(f"Using stale cached data for {symbol}")
            df = load_from_cache(symbol, interval)
            if df is not None:
                return add_technical_indicators(df)
        
        raise


def load_multiple_symbols(
    symbols: list[str],
    interval: str,
    lookback_days: int,
    force_refresh: bool = False
) -> dict[str, pd.DataFrame]:
    """Load data for multiple symbols.
    
    Args:
        symbols: List of trading symbols
        interval: Time interval
        lookback_days: Days of historical data
        force_refresh: Force refresh from source
        
    Returns:
        Dictionary mapping symbols to DataFrames
    """
    results = {}
    
    for symbol in symbols:
        try:
            df = load_ohlcv(symbol, interval, lookback_days, force_refresh)
            results[symbol] = df
            
        except Exception as e:
            logger.error(f"Failed to load {symbol}: {e}")
            # Continue with other symbols
            
    return results


def get_latest_price(symbol: str) -> Optional[float]:
    """Get latest price for symbol.
    
    Args:
        symbol: Trading symbol
        
    Returns:
        Latest price or None if unavailable
    """
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        
        # Try different price fields
        for price_field in ["regularMarketPrice", "currentPrice", "previousClose"]:
            if price_field in info and info[price_field] is not None:
                return float(info[price_field])
        
        return None
        
    except Exception as e:
        logger.error(f"Failed to get latest price for {symbol}: {e}")
        return None