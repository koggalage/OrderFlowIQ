"""SMC Signals - Smart Money Concepts trading signals with ML."""

__version__ = "0.1.0"
__author__ = "SMC Signals Team"
__email__ = "contact@smcsignals.com"
__description__ = "Complete SMC trading system with ML-powered signal ranking"

# Import only config to avoid circular imports
from .config import get_settings

__all__ = ["get_settings"]