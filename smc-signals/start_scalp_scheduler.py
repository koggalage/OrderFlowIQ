"""Start the scalping signal scheduler."""
import subprocess
import sys
from pathlib import Path

def start_scalp_scheduler():
    """Start the scalping scheduler process."""
    script_path = Path(__file__).parent / "scalp_scheduler.py"
    
    print("🚀 Starting Scalping Signal Scheduler...")
    print("   Real-time signals every 30 seconds")
    print("   Using OANDA live data")
    print("   Press Ctrl+C to stop")
    print()
    
    try:
        # Run the scheduler
        subprocess.run([sys.executable, str(script_path)], check=True)
    except KeyboardInterrupt:
        print("\n⏹️  Scheduler stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running scheduler: {e}")

if __name__ == "__main__":
    start_scalp_scheduler()