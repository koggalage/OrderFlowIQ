"""Configuration management for SMC Signals."""

import os
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="SMC_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_nested_delimiter="__",
    )

    # Trading symbols
    symbols_str: str = Field(
        default="EURUSD=X,GBPUSD=X,USDJPY=X,AUDUSD=X,NZDUSD=X,USDCAD=X,USDCHF=X,GC=F",
        description="Comma-separated list of trading symbols to analyze"
    )
    
    @property
    def symbols(self) -> List[str]:
        """Get symbols as list."""
        return [s.strip() for s in self.symbols_str.split(',') if s.strip()]
    
    # Data configuration
    timeframe: str = Field(default="1h", description="Chart timeframe")
    lookback_days: int = Field(default=600, description="Days of historical data (1.6 years, safe API limit)")
    horizon_bars: int = Field(default=24, description="Bars to evaluate for labels")
    
    # Risk management parameters
    atr_mult_sl: float = Field(default=1.0, description="ATR multiplier for stop loss")
    rr_targets_str: str = Field(default="1.5,2.0", description="Comma-separated risk-reward targets")
    min_confidence: float = Field(default=0.65, description="Minimum signal confidence")
    
    @property
    def rr_targets(self) -> List[float]:
        """Get RR targets as list of floats."""
        return [float(s.strip()) for s in self.rr_targets_str.split(',') if s.strip()]
    
    @property
    def data_lookback_days(self) -> int:
        """Get data lookback days (alias for lookback_days)."""
        return self.lookback_days
    
    # Storage paths
    data_dir: str = Field(default="./data", description="Data storage directory")
    db_path: str = Field(default="./signals.db", description="SQLite database path")
    models_path: str = Field(default="./models", description="Model storage directory")
    
    # Timezone and sessions
    tz: str = Field(default="Asia/Singapore", description="Timezone for market sessions")
    
    # ML hyperparameters
    n_estimators: int = Field(default=100, description="Number of trees in ensemble")
    max_depth: int = Field(default=6, description="Maximum tree depth")
    learning_rate: float = Field(default=0.1, description="Learning rate")
    
    # SMC detection parameters
    swing_k: int = Field(default=3, description="K parameter for swing detection")
    liquidity_tolerance: float = Field(default=0.0002, description="Tolerance for equal levels")
    
    # Telegram notifications
    telegram_bot_token: str = Field(default="", description="Telegram bot token")
    telegram_recipients: str = Field(default="", description="Comma-separated list of @channels or chat IDs")
    telegram_enabled: bool = Field(default=False, description="Enable Telegram notifications")
    telegram_timeout: int = Field(default=10, description="Request timeout in seconds")
    
    def get_data_dir(self) -> Path:
        """Get data directory as Path object."""
        path = Path(self.data_dir)
        path.mkdir(exist_ok=True)
        return path
    
    def get_db_path(self) -> Path:
        """Get database path as Path object."""
        return Path(self.db_path)
    
    def get_models_path(self) -> Path:
        """Get models directory as Path object."""
        path = Path(self.models_path)
        path.mkdir(exist_ok=True)
        return path
    
    @property
    def symbols_str_old(self) -> str:
        """Get symbols as comma-separated string."""
        return ",".join(self.symbols)


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Reset settings (useful for testing)."""
    global _settings
    _settings = None