#!/usr/bin/env python3
"""
Start the SMC Signals automated scheduler.
This script will run the signal generation pipeline automatically every 15 minutes.
"""

import sys
import signal
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

from smc_signals.scheduler import start_scheduler

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    print("\nShutting down scheduler...")
    sys.exit(0)

if __name__ == "__main__":
    print("Starting SMC Signals Automated Scheduler...")
    print("Signal generation will run at 0, 15, 30, 45 minutes of every hour")
    print("Press Ctrl+C to stop")
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        start_scheduler()
        
        # Keep the script running
        print("Scheduler started successfully!")
        
        # Use a simple infinite loop instead of signal.pause() for Windows compatibility
        import time
        while True:
            time.sleep(1)
        
    except KeyboardInterrupt:
        print("\nScheduler stopped by user")
    except Exception as e:
        print(f"Error starting scheduler: {e}")
        sys.exit(1)