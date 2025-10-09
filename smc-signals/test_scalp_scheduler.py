"""Test the scalping scheduler functionality."""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set API key
os.environ['SMC_OANDA_API_KEY'] = '42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8'

from scalp_scheduler import ScalpScheduler
import time

def test_scalp_scheduler():
    """Test the scalping scheduler functionality."""
    print("🔍 Testing Scalping Scheduler...")
    
    # Create scheduler
    scheduler = ScalpScheduler()
    
    # Test configuration
    status = scheduler.get_status()
    print(f"\nScheduler Configuration:")
    print(f"  Data Source: {status['data_source']}")
    print(f"  Symbols: {', '.join(status['symbols'])}")
    print(f"  Interval: {status['interval']}")
    
    # Test signal generation (single run)
    print(f"\n🚀 Testing signal generation...")
    try:
        scheduler._generate_signals()
        print("✅ Signal generation test completed")
        
        # Show stats
        stats = scheduler.stats
        print(f"  Signals Generated: {stats['signals_generated']}")
        print(f"  Runtime: {stats['avg_runtime']:.2f}s")
        
    except Exception as e:
        print(f"❌ Signal generation failed: {e}")
    
    # Test scheduler for 3 minutes
    print(f"\n⏰ Testing scheduler for 3 minutes (6 cycles)...")
    print("   Press Ctrl+C to stop early")
    
    try:
        scheduler.start()
        
        # Run for 3 minutes
        for i in range(6):
            print(f"   Cycle {i+1}/6 - waiting 30 seconds...")
            time.sleep(30)
            
            # Show current stats
            stats = scheduler.stats
            print(f"     Runs: {stats['runs']}, Signals: {stats['signals_generated']}")
        
        scheduler.stop()
        print("✅ Scheduler test completed successfully")
        
        # Final stats
        final_stats = scheduler.stats
        print(f"\nFinal Statistics:")
        print(f"  Total Runs: {final_stats['runs']}")
        print(f"  Total Signals: {final_stats['signals_generated']}")
        print(f"  Notifications Sent: {final_stats['notifications_sent']}")
        print(f"  Average Runtime: {final_stats['avg_runtime']:.2f}s")
        
    except KeyboardInterrupt:
        print("\n⏹️  Test stopped by user")
        scheduler.stop()

if __name__ == "__main__":
    test_scalp_scheduler()