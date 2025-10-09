"""OANDA API integration for fetching real-time and historical data."""

import os
import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import pytz
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


class OandaClient:
    """OANDA API client for fetching forex and CFD data."""
    
    def __init__(self, account_id: str = None, api_key: str = None, base_url: str = None):
        """Initialize OANDA client."""
        self.api_key = api_key or os.environ.get('OANDA_API_KEY', '') or os.environ.get('SMC_OANDA_API_KEY', '')
        self.base_url = base_url or os.environ.get('OANDA_BASE_URL', '') or os.environ.get('SMC_OANDA_BASE_URL', 'https://api-fxpractice.oanda.com')
        
        # For web API tokens, account_id is not required for instrument data
        self.account_id = account_id or os.environ.get('OANDA_ACCOUNT_ID', '') or os.environ.get('SMC_OANDA_ACCOUNT_ID', '')
        
        if not self.api_key:
            raise ValueError("OANDA API key must be provided via OANDA_API_KEY or SMC_OANDA_API_KEY environment variable")
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # Symbol mapping: Yahoo -> OANDA
        self.symbol_map = {
            'EURUSD=X': 'EUR_USD',
            'GBPUSD=X': 'GBP_USD', 
            'USDJPY=X': 'USD_JPY',
            'USDCHF=X': 'USD_CHF',
            'AUDUSD=X': 'AUD_USD',
            'USDCAD=X': 'USD_CAD',
            'NZDUSD=X': 'NZD_USD',
            'EURJPY=X': 'EUR_JPY',
            'GBPJPY=X': 'GBP_JPY',
            'EURGBP=X': 'EUR_GBP',
            'XAUUSD=X': 'XAU_USD',  # Gold
            'GC=F': 'XAU_USD',      # Gold futures -> Gold spot
            'XAGUSD=X': 'XAG_USD',  # Silver
            'SI=F': 'XAG_USD',      # Silver futures -> Silver spot
            'WTI': 'BCO_USD',       # Oil (Crude Oil WTI -> Brent Crude)
            'CL=F': 'BCO_USD',      # Oil futures
            # Add more mappings as needed
        }
        
        # Reverse mapping: OANDA -> Yahoo
        self.reverse_symbol_map = {v: k for k, v in self.symbol_map.items()}
        
        # Timeframe mapping
        self.timeframe_map = {
            '1m': 'M1',
            '2m': 'M2',
            '5m': 'M5',
            '15m': 'M15',
            '30m': 'M30',
            '1h': 'H1',
            '2h': 'H2', 
            '4h': 'H4',
            '1d': 'D',
            '1w': 'W',
            '1M': 'M'
        }
    
    def map_symbol(self, yahoo_symbol: str) -> str:
        """Convert Yahoo symbol to OANDA symbol."""
        oanda_symbol = self.symbol_map.get(yahoo_symbol, yahoo_symbol)
        logger.debug(f"Mapped {yahoo_symbol} -> {oanda_symbol}")
        return oanda_symbol
    
    def map_timeframe(self, timeframe: str) -> str:
        """Convert our timeframe to OANDA granularity."""
        oanda_timeframe = self.timeframe_map.get(timeframe, timeframe)
        logger.debug(f"Mapped {timeframe} -> {oanda_timeframe}")
        return oanda_timeframe
    
    def _get_max_count_for_granularity(self, granularity: str) -> int:
        """Get maximum count based on OANDA granularity limits."""
        # OANDA has different limits for different timeframes
        limits = {
            'M1': 500,    # 1 minute - up to 500 candles
            'M2': 500,    # 2 minutes
            'M5': 500,    # 5 minutes
            'M15': 500,   # 15 minutes
            'M30': 500,   # 30 minutes
            'H1': 500,    # 1 hour
            'H2': 500,    # 2 hours
            'H4': 500,    # 4 hours
            'D': 500,     # Daily
            'W': 500,     # Weekly
            'M': 500      # Monthly
        }
        return limits.get(granularity, 500)
    
    def fetch_candles(self, symbol: str, timeframe: str, count: int = 500, 
                     start_time: Optional[datetime] = None, 
                     end_time: Optional[datetime] = None) -> Optional[pd.DataFrame]:
        """
        Fetch OHLCV candles from OANDA.
        
        Args:
            symbol: Yahoo symbol (will be mapped to OANDA)
            timeframe: Timeframe (1m, 5m, 15m, 1h, 4h, 1d)
            count: Number of candles to fetch (max 5000)
            start_time: Start time for historical data
            end_time: End time for historical data
            
        Returns:
            DataFrame with OHLCV data or None if failed
        """
        try:
            # Map symbol and timeframe
            oanda_symbol = self.map_symbol(symbol)
            granularity = self.map_timeframe(timeframe)
            
            # Build URL
            url = f"{self.base_url}/v3/instruments/{oanda_symbol}/candles"
            
            # Build parameters
            params = {
                'granularity': granularity,
                'price': 'M'  # Mid prices
            }
            
            # Add time parameters
            if start_time and end_time:
                # Convert to UTC and format properly for OANDA
                start_utc = start_time.astimezone(pytz.UTC) if start_time.tzinfo else start_time.replace(tzinfo=pytz.UTC)
                end_utc = end_time.astimezone(pytz.UTC) if end_time.tzinfo else end_time.replace(tzinfo=pytz.UTC)
                
                # Format as ISO string without timezone info, then add Z
                params['from'] = start_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
                params['to'] = end_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
            else:
                # OANDA has different limits for different timeframes
                max_count = min(count, self._get_max_count_for_granularity(granularity))
                params['count'] = max_count
            
            logger.info(f"Fetching OANDA data: {oanda_symbol} {granularity} (count={count})")
            
            # Make request
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            
            if response.status_code != 200:
                logger.error(f"OANDA API error {response.status_code}: {response.text}")
                response.raise_for_status()
            
            data = response.json()
            candles = data.get('candles', [])
            
            if not candles:
                logger.warning(f"No candles returned for {oanda_symbol}")
                return None
            
            # Convert to DataFrame
            df = self._parse_candles(candles)
            
            if df is not None:
                logger.info(f"Fetched {len(df)} candles for {symbol} ({oanda_symbol})")
            
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch OANDA data for {symbol}: {e}")
            return None
    
    def _parse_candles(self, candles: List[Dict[str, Any]]) -> Optional[pd.DataFrame]:
        """Parse OANDA candles response into DataFrame."""
        try:
            rows = []
            
            for candle in candles:
                if not candle.get('complete', True):
                    continue  # Skip incomplete candles
                
                mid = candle.get('mid', {})
                if not mid:
                    continue
                
                row = {
                    'timestamp': candle['time'],
                    'open': float(mid['o']),
                    'high': float(mid['h']),
                    'low': float(mid['l']),
                    'close': float(mid['c']),
                    'volume': int(candle.get('volume', 1))  # OANDA doesn't provide volume for FX
                }
                rows.append(row)
            
            if not rows:
                return None
            
            df = pd.DataFrame(rows)
            
            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
            
            # Ensure timezone aware (UTC from OANDA)
            if df.index.tz is None:
                df.index = df.index.tz_localize('UTC')
            
            # Sort by timestamp
            df.sort_index(inplace=True)
            
            return df
            
        except Exception as e:
            logger.error(f"Failed to parse OANDA candles: {e}")
            return None
    
    def get_latest_price(self, symbol: str) -> Optional[float]:
        """Get latest price for symbol."""
        try:
            oanda_symbol = self.map_symbol(symbol)
            url = f"{self.base_url}/v3/instruments/{oanda_symbol}/candles"
            
            params = {
                'granularity': 'M1',
                'count': 1,
                'price': 'M'
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            candles = data.get('candles', [])
            
            if candles and candles[0].get('mid'):
                return float(candles[0]['mid']['c'])
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get latest price for {symbol}: {e}")
            return None
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Test connection by fetching EUR_USD candle data."""
        try:
            # For web API tokens, test connection with a simple candle request
            url = f"{self.base_url}/v3/instruments/EUR_USD/candles"
            params = {
                'granularity': 'H1',
                'count': 1,
                'price': 'M'
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            candles = data.get('candles', [])
            if candles:
                return {
                    'connection_test': 'success',
                    'test_symbol': 'EUR_USD',
                    'latest_price': candles[0].get('mid', {}).get('c', 'N/A'),
                    'timestamp': candles[0].get('time', 'N/A')
                }
            else:
                return None
                
        except Exception as e:
            logger.error(f"Failed to test OANDA connection: {e}")
            return None
    
    def get_instruments_info(self) -> Optional[Dict[str, Any]]:
        """Get instruments information as a connection test."""
        try:
            # Web API tokens don't support instruments endpoint, use candle test instead
            return self.get_account_info()
        except Exception as e:
            logger.error(f"Failed to get instruments info: {e}")
            return None


def normalize_oanda_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize OANDA data to match our standard format."""
    if df is None or df.empty:
        return df
    
    # Ensure required columns exist
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in required_cols:
        if col not in df.columns:
            if col == 'volume':
                df[col] = 1  # Default volume for FX
            else:
                raise ValueError(f"Missing required column: {col}")
    
    # Ensure correct data types
    for col in ['open', 'high', 'low', 'close']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    df['volume'] = pd.to_numeric(df['volume'], errors='coerce').fillna(1).astype(int)
    
    # Remove any rows with NaN prices
    df = df.dropna(subset=['open', 'high', 'low', 'close'])
    
    return df


def calculate_lookback_time(lookback_days: int, timeframe: str) -> datetime:
    """Calculate start time for historical data fetch."""
    now = datetime.now(pytz.UTC)
    
    # Add some buffer for weekends and holidays
    buffer_days = {
        '1m': 1,
        '5m': 1, 
        '15m': 2,
        '1h': 3,
        '4h': 7,
        '1d': 14
    }.get(timeframe, 7)
    
    total_days = lookback_days + buffer_days
    start_time = now - timedelta(days=total_days)
    
    return start_time