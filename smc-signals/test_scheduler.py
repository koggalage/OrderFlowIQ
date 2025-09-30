#!/usr/bin/env python3
"""
Test the SMC Signals scheduler functionality.
"""

import sys
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

from smc_signals.scheduler.scheduler import SignalScheduler
from smc_signals.config import Settings
import time

def test_scheduler():
    """Test the scheduler functionality."""
    print("Testing SMC Signals Scheduler...")
    
    # Initialize config
    config = Settings()
    
    # Create scheduler instance
    scheduler = SignalScheduler(config)
    
    print("Running signal generation manually...")
    
    try:
        # Run signal generation once manually
        scheduler.run_signal_generation()
        print("✅ Signal generation completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during signal generation: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = test_scheduler()
    
    if success:
        print("\n✅ Scheduler test passed!")
        print("You can now start the automated scheduler with: python start_scheduler.py")
    else:
        print("\n❌ Scheduler test failed!")
        sys.exit(1)