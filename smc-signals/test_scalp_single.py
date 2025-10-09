"""Simple test of scalp scheduler - single run."""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set API key
os.environ['SMC_OANDA_API_KEY'] = '42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8'

def test_single_run():
    """Test single signal generation run."""
    print("🔍 Testing Single Scalping Signal Generation...")
    
    try:
        from scalp_scheduler import ScalpScheduler
        
        # Create scheduler
        scheduler = ScalpScheduler()
        
        print("✅ Scheduler created successfully")
        print(f"Data source: {scheduler.config.data_source}")
        print(f"Symbols: {', '.join(scheduler.symbols)}")
        
        # Test single signal generation
        print("\n🚀 Running single signal generation...")
        scheduler._generate_signals()
        
        # Show results
        stats = scheduler.stats
        print(f"✅ Generation completed:")
        print(f"  Signals generated: {stats['signals_generated']}")
        print(f"  Runtime: {stats['avg_runtime']:.2f}s")
        print(f"  Notifications sent: {stats['notifications_sent']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_single_run()
    if success:
        print("\n🎉 Scalping scheduler test completed successfully!")
    else:
        print("\n❌ Scalping scheduler test failed!")