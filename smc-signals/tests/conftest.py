"""Test configuration and utilities."""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from smc_signals.config import Settings


@pytest.fixture
def settings():
    """Test settings fixture."""
    return Settings(
        symbols=["EURUSD", "GBPUSD"],
        timeframe="1h",
        data_lookback_days=30,
        analysis_lookback_days=5,
        database_path="test_smc_signals.db",
        cache_path="test_cache",
        models_path="test_models"
    )


@pytest.fixture
def sample_ohlcv_data():
    """Generate sample OHLCV data for testing."""
    np.random.seed(42)
    
    dates = pd.date_range(
        start=datetime.now() - timedelta(days=30),
        end=datetime.now(),
        freq="1H"
    )
    
    # Generate realistic price data
    base_price = 1.1000
    price_changes = np.random.normal(0, 0.0005, len(dates))
    prices = base_price + np.cumsum(price_changes)
    
    data = pd.DataFrame({
        "open": prices,
        "high": prices + np.random.uniform(0, 0.0020, len(dates)),
        "low": prices - np.random.uniform(0, 0.0020, len(dates)),
        "close": prices + np.random.uniform(-0.0010, 0.0010, len(dates)),
        "volume": np.random.randint(1000, 10000, len(dates))
    }, index=dates)
    
    # Ensure OHLC consistency
    data["high"] = data[["open", "high", "close"]].max(axis=1)
    data["low"] = data[["open", "low", "close"]].min(axis=1)
    
    return data


@pytest.fixture
def sample_swing_points():
    """Generate sample swing points."""
    from smc_signals.smc.swings import SwingPoint, SwingType
    
    base_time = datetime.now() - timedelta(days=5)
    
    return [
        SwingPoint(
            index=base_time,
            price=1.1000,
            swing_type=SwingType.HIGH,
            strength=0.8
        ),
        SwingPoint(
            index=base_time + timedelta(hours=12),
            price=1.0950,
            swing_type=SwingType.LOW,
            strength=0.7
        ),
        SwingPoint(
            index=base_time + timedelta(days=1),
            price=1.1050,
            swing_type=SwingType.HIGH,
            strength=0.9
        )
    ]


@pytest.fixture
def sample_features():
    """Generate sample feature data."""
    np.random.seed(42)
    
    dates = pd.date_range(
        start=datetime.now() - timedelta(days=5),
        end=datetime.now(),
        freq="1H"
    )
    
    n_samples = len(dates)
    
    features = pd.DataFrame({
        # Price features
        "rsi_14": np.random.uniform(20, 80, n_samples),
        "atr_14": np.random.uniform(0.0010, 0.0050, n_samples),
        "bb_position": np.random.uniform(0, 1, n_samples),
        
        # Volume features
        "volume_sma_ratio": np.random.uniform(0.5, 2.0, n_samples),
        "volume_trend": np.random.choice([-1, 0, 1], n_samples),
        
        # SMC features
        "recent_bos": np.random.choice([0, 1], n_samples, p=[0.8, 0.2]),
        "recent_choch": np.random.choice([0, 1], n_samples, p=[0.9, 0.1]),
        "liquidity_sweep": np.random.choice([0, 1], n_samples, p=[0.85, 0.15]),
        "order_block_nearby": np.random.choice([0, 1], n_samples, p=[0.7, 0.3]),
        "fvg_nearby": np.random.choice([0, 1], n_samples, p=[0.6, 0.4]),
        
        # Session features
        "london_session": np.random.choice([0, 1], n_samples, p=[0.7, 0.3]),
        "ny_session": np.random.choice([0, 1], n_samples, p=[0.7, 0.3]),
        "tokyo_session": np.random.choice([0, 1], n_samples, p=[0.8, 0.2]),
        
        # Market structure
        "market_structure_bullish": np.random.choice([0, 1], n_samples, p=[0.5, 0.5]),
        "trend_strength": np.random.uniform(0, 1, n_samples),
        
        # EMA features
        "ema_bullish_alignment": np.random.choice([0, 1], n_samples, p=[0.6, 0.4]),
        "price_above_ema_21": np.random.choice([0, 1], n_samples, p=[0.5, 0.5]),
        
        # Volatility features
        "volatility_regime": np.random.choice([0, 1, 2], n_samples, p=[0.3, 0.4, 0.3]),
        "price_momentum": np.random.uniform(-1, 1, n_samples)
    }, index=dates)
    
    return features


@pytest.fixture
def sample_labels():
    """Generate sample binary labels."""
    np.random.seed(42)
    
    dates = pd.date_range(
        start=datetime.now() - timedelta(days=5),
        end=datetime.now(),
        freq="1H"
    )
    
    # Generate labels with some correlation to features
    labels = np.random.choice([0, 1], len(dates), p=[0.7, 0.3])
    
    return pd.Series(labels, index=dates, name="label")