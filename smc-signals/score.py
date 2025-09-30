#!/usr/bin/env python3
"""
SMC Signals - Entry point for signal scoring.

Usage:
    python score.py [options]
    
Examples:
    python score.py --symbols EURUSD GBPUSD --min-confidence 70
    python score.py --save-to-db --output-file signals.json
    python score.py --max-signals 5 --quiet
"""

from smc_signals.cli.score import main

if __name__ == "__main__":
    main()