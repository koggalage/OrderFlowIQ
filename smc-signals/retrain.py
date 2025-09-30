#!/usr/bin/env python3
"""
SMC Signals - Entry point for model retraining.

Usage:
    python retrain.py [options]
    
Examples:
    python retrain.py --symbols EURUSD GBPUSD USDJPY
    python retrain.py --lookback-days 180 --n-trials 100
    python retrain.py --force --notes "Manual retrain after system update"
"""

from smc_signals.cli.retrain import main

if __name__ == "__main__":
    main()