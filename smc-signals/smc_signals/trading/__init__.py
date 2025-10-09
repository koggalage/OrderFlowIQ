"""Trading module for automated execution of signals."""

from .oanda_trading import OandaTradingClient
from .auto_trading import AutoTradingManager

__all__ = ['OandaTradingClient', 'AutoTradingManager']