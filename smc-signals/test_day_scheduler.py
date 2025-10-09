#!/usr/bin/env python3
"""
Test DAY Scheduler Integration
Quick test to verify DAY signal generation works in the scheduler.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smc_signals.config import Settings
from smc_signals.scheduler.scheduler import SignalScheduler

def test_day_scheduler():
    """Test DAY signal generation through scheduler."""
    print("🎯 Testing DAY Scheduler Integration...")
    
    try:
        # Initialize configuration and scheduler
        config = Settings()
        scheduler = SignalScheduler(config)
        
        print("Running DAY signal generation pipeline...")
        
        # Test the DAY signal generation method directly
        scheduler.run_day_signal_generation()
        
        print("✅ DAY scheduler integration test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error testing DAY scheduler: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main test function."""
    print("🚀 Starting DAY Scheduler Integration Test")
    print("="*50)
    
    # Test DAY scheduler integration
    test_day_scheduler()
    
    print("\n" + "="*50)
    print("🎯 DAY Scheduler Integration Test Complete!")

if __name__ == "__main__":
    main()