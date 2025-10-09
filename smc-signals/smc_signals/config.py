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
    data_source: str = Field(default="oanda", description="Data source: 'yfinance' or 'oanda'")
    timeframe: str = Field(default="5m", description="Chart timeframe (5m for scalping)")
    lookback_days: int = Field(default=30, description="Days of historical data (30 days for scalping)")
    horizon_bars: int = Field(default=6, description="Bars to evaluate for labels (30 minutes for scalping)")
    
    # OANDA API configuration
    oanda_account_id: str = Field(default="", description="OANDA account ID")
    oanda_api_key: str = Field(default="", description="OANDA API key")
    oanda_base_url: str = Field(default="https://api-fxpractice.oanda.com", description="OANDA API base URL")
    
    # Auto-trading configuration
    auto_trading_enabled: bool = Field(default=True, description="Enable automatic trading for SCALP signals")
    trading_sl_pips: int = Field(default=12, description="Stop loss in pips for scalping (tight stops)")
    trading_tp_pips: int = Field(default=18, description="Take profit in pips for scalping (quick targets)")
    trading_risk_percent: float = Field(default=0.5, description="Risk percentage of balance per scalp trade (smaller size)")
    min_signal_confidence: float = Field(default=0.70, description="Minimum signal confidence for trading (70% for quality)")
    trading_bot_token: str = Field(default="", description="Telegram bot token for trading confirmations")
    trading_chat_id: str = Field(default="", description="Chat ID for trading confirmations")
    
    # Risk management parameters
    atr_mult_sl: float = Field(default=1.0, description="ATR multiplier for stop loss")
    rr_targets_str: str = Field(default="1.5,2.0", description="Comma-separated risk-reward targets")
    min_confidence: float = Field(default=0.65, description="Minimum signal confidence")
    
    # SCALP pipeline settings
    scalp_enabled: bool = Field(default=True, description="Enable SCALP signal detection")
    scalp_min_confidence: float = Field(default=0.65, description="Minimum confidence for SCALP signals")
    
    @property
    def min_confidence_threshold(self) -> float:
        """Get minimum confidence threshold (unified for both pipelines)."""
        return self.min_confidence
    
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
    
    # ML hyperparameters - optimized for scalping
    n_estimators: int = Field(default=150, description="Number of trees (more for scalping precision)")
    max_depth: int = Field(default=4, description="Shallow trees for scalping (prevent overfitting)")
    learning_rate: float = Field(default=0.05, description="Lower learning rate for scalping stability")
    
    # SMC detection parameters
    swing_k: int = Field(default=3, description="K parameter for swing detection")
    liquidity_tolerance: float = Field(default=0.0002, description="Tolerance for equal levels")
    
    # Telegram notifications - Separate bots for different signal types
    telegram_scalp_bot_token: str = Field(default="", description="Telegram bot token for SCALP signals")
    telegram_scalp_recipients: str = Field(default="", description="Chat IDs for SCALP signals")
    telegram_swing_bot_token: str = Field(default="", description="Telegram bot token for SWING signals")
    telegram_swing_recipients: str = Field(default="", description="Chat IDs for SWING signals")
    telegram_day_bot_token: str = Field(default="", description="Telegram bot token for DAY signals")
    telegram_day_recipients: str = Field(default="", description="Chat IDs for DAY signals")
    
    # Legacy telegram settings (for backward compatibility)
    telegram_bot_token: str = Field(default="", description="Telegram bot token (legacy)")
    telegram_recipients: str = Field(default="", description="Comma-separated list of @channels or chat IDs (legacy)")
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