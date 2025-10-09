"""Unified data fetching with OANDA and yfinance support."""

from datetime import datetime, timedelta
from typing import Optional
import pandas as pd
from smc_signals.config import get_settings
from smc_signals.data.fetch import fetch_yfinance_data, map_timeframe_to_yfinance
from smc_signals.data.oanda_client import OandaClient, normalize_oanda_data, calculate_lookback_time
from smc_signals.data.ohlcv_schema import (
    add_technical_indicators,
    ensure_timezone_aware,
    normalize_yfinance_data,
)
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


def fetch_unified_data(
    symbol: str,
    interval: str,
    start_date: datetime,
    end_date: Optional[datetime] = None,
    lookback_days: Optional[int] = None
) -> pd.DataFrame:
    """
    Fetch data using configured data source (OANDA or yfinance).
    
    Args:
        symbol: Trading symbol
        interval: Timeframe interval
        start_date: Start date for data
        end_date: End date for data (None for now)
        lookback_days: Number of days to look back (for OANDA)
        
    Returns:
        Normalized OHLCV DataFrame
        
    Raises:
        ValueError: If data fetch fails
    """
    settings = get_settings()
    data_source = settings.data_source.lower()
    
    logger.info(f"Fetching data from {data_source}: {symbol} {interval}")
    
    try:
        if data_source == "oanda":
            return _fetch_oanda_data(symbol, interval, start_date, end_date, lookback_days)
        else:
            return _fetch_yfinance_data(symbol, interval, start_date, end_date)
    except Exception as e:
        logger.error(f"Failed to fetch data from {data_source}: {e}")
        # Fallback to alternative source
        if data_source == "oanda":
            logger.info("Falling back to yfinance...")
            return _fetch_yfinance_data(symbol, interval, start_date, end_date)
        else:
            logger.info("Falling back to OANDA...")
            return _fetch_oanda_data(symbol, interval, start_date, end_date, lookback_days)


def _fetch_oanda_data(
    symbol: str,
    interval: str,
    start_date: datetime,
    end_date: Optional[datetime] = None,
    lookback_days: Optional[int] = None
) -> pd.DataFrame:
    """Fetch data from OANDA."""
    settings = get_settings()
    
    # Initialize OANDA client (account_id is optional for web API tokens)
    client = OandaClient(
        account_id=settings.oanda_account_id if settings.oanda_account_id else None,
        api_key=settings.oanda_api_key,
        base_url=settings.oanda_base_url
    )
    
    # Calculate count from lookback days if provided
    count = 200  # Conservative default for OANDA
    if lookback_days:
        # Estimate number of bars based on timeframe
        bars_per_day = {
            '1m': 1440,
            '5m': 288,
            '15m': 96,
            '30m': 48,
            '1h': 24,
            '4h': 6,
            '1d': 1
        }.get(interval, 24)
        estimated_count = lookback_days * bars_per_day
        count = min(estimated_count, 500)  # OANDA limit
    
    # Fetch data
    df = client.fetch_candles(
        symbol=symbol,
        timeframe=interval,
        count=count,
        start_time=start_date,
        end_time=end_date
    )
    
    if df is None or df.empty:
        raise ValueError(f"No data returned from OANDA for {symbol}")
    
    # Normalize data
    df = normalize_oanda_data(df)
    df = ensure_timezone_aware(df)
    
    logger.info(f"Fetched {len(df)} bars from OANDA for {symbol} {interval}")
    return df


def _fetch_yfinance_data(
    symbol: str,
    interval: str,
    start_date: datetime,
    end_date: Optional[datetime] = None
) -> pd.DataFrame:
    """Fetch data from yfinance."""
    yf_interval = map_timeframe_to_yfinance(interval)
    df = fetch_yfinance_data(symbol, yf_interval, start_date, end_date)
    
    if df is None or df.empty:
        raise ValueError(f"No data returned from yfinance for {symbol}")
    
    return df


def get_latest_price_unified(symbol: str) -> Optional[float]:
    """Get latest price using configured data source."""
    settings = get_settings()
    data_source = settings.data_source.lower()
    
    try:
        if data_source == "oanda":
            client = OandaClient(
                account_id=settings.oanda_account_id if settings.oanda_account_id else None,
                api_key=settings.oanda_api_key,
                base_url=settings.oanda_base_url
            )
            return client.get_latest_price(symbol)
        else:
            from smc_signals.data.fetch import get_latest_price
            return get_latest_price(symbol)
    except Exception as e:
        logger.error(f"Failed to get latest price from {data_source}: {e}")
        return None


def test_data_source_connection() -> bool:
    """Test connection to configured data source."""
    settings = get_settings()
    data_source = settings.data_source.lower()
    
    logger.info(f"Testing {data_source} connection...")
    
    try:
        if data_source == "oanda":
            client = OandaClient(
                account_id=settings.oanda_account_id if settings.oanda_account_id else None,
                api_key=settings.oanda_api_key,
                base_url=settings.oanda_base_url
            )
            
            # Test connection with instruments endpoint
            info = client.get_account_info()
            if info:
                logger.info("✅ OANDA connection successful")
                return True
            else:
                logger.error("❌ OANDA connection failed")
                return False
        else:
            # Test yfinance with a simple request
            test_symbol = "EURUSD=X"
            end_date = datetime.now()
            start_date = end_date - timedelta(days=1)
            
            df = _fetch_yfinance_data(test_symbol, "1h", start_date, end_date)
            if df is not None and len(df) > 0:
                logger.info("✅ yfinance connection successful")
                return True
            else:
                logger.error("❌ yfinance connection failed")
                return False
                
    except Exception as e:
        logger.error(f"❌ {data_source} connection test failed: {e}")
        return False