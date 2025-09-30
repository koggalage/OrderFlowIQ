#!/usr/bin/env python3
"""
SMC Signals - Entry point for retraining models.

Usage:
    python -m smc_signals.retrain [options]
    
Examples:
    python -m smc_signals.retrain --symbols EURUSD GBPUSD
    python -m smc_signals.retrain --lookback-days 180 --n-trials 100
    python -m smc_signals.retrain --force --notes "Manual retrain after parameter adjustment"
"""

from smc_signals.cli.retrain import main

if __name__ == "__main__":
    main()