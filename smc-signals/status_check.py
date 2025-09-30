#!/usr/bin/env python3
"""
Quick Status Check for SMC Signals
Shows if the system is running and recent activity
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

def check_scheduler_running():
    """Check if scheduler service is running"""
    try:
        # Check for Python processes running our scheduler
        result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe'], 
                              capture_output=True, text=True)
        return 'python.exe' in result.stdout
    except:
        return False

def get_latest_logs(count=5):
    """Get latest execution logs"""
    try:
        with open('run_logs.json', 'r') as f:
            logs = json.load(f)
        return logs[-count:] if logs else []
    except:
        return []

def format_duration(seconds):
    """Format duration in seconds to readable format"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    else:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.1f}s"

def main():
    """Main status check"""
    print("🔍 SMC SIGNALS - QUICK STATUS CHECK")
    print("=" * 45)
    
    # Check if scheduler is running
    scheduler_running = check_scheduler_running()
    print(f"📡 Scheduler Service: {'🟢 RUNNING' if scheduler_running else '🔴 STOPPED'}")
    
    # Check logs
    logs = get_latest_logs(5)
    
    if not logs:
        print("📝 Execution Logs: ❌ No logs found")
        print("\n💡 To start the system, run: python start_app.py")
        return
    
    latest = logs[-1]
    latest_time = datetime.fromisoformat(latest.get('timestamp', '').replace('Z', '+00:00'))
    now = datetime.now()
    time_since = now - latest_time.replace(tzinfo=None)
    
    print(f"📝 Execution Logs: ✅ {len(logs)} recent executions")
    print(f"🕐 Last Execution: {latest_time.strftime('%H:%M:%S')} ({format_duration(time_since.total_seconds())} ago)")
    
    # Recent activity summary
    successful = len([log for log in logs if log.get('status') == 'success'])
    total_signals = sum(log.get('signals_generated', 0) for log in logs)
    
    print(f"📊 Recent Activity: {successful}/{len(logs)} successful, {total_signals} signals generated")
    
    # Show latest executions
    print(f"\n📋 LAST {len(logs)} EXECUTIONS:")
    print("-" * 45)
    
    for log in logs:
        time_str = datetime.fromisoformat(log.get('timestamp', '').replace('Z', '+00:00')).strftime('%H:%M:%S')
        status = log.get('status', 'unknown')
        signals = log.get('signals_generated', 0)
        duration = format_duration(log.get('duration', 0))
        
        status_icon = "✅" if status == "success" else "❌"
        print(f"{time_str} {status_icon} {status:<8} {signals} signals ({duration})")
    
    # Next execution prediction (every 3 minutes for testing)
    current_minute = now.minute
    next_minute = ((current_minute // 3) + 1) * 3
    
    if next_minute >= 60:
        next_execution = now.replace(hour=now.hour + 1, minute=0, second=0, microsecond=0)
    else:
        next_execution = now.replace(minute=next_minute, second=0, microsecond=0)
    
    time_until = next_execution - now
    minutes_until = int(time_until.total_seconds() / 60)
    
    print(f"\n⏰ Next Execution: {next_execution.strftime('%H:%M')} (in {minutes_until} minutes)")
    print(f"🌐 Dashboard: http://localhost:8511")
    
    # Status summary
    if time_since.total_seconds() < 1200:  # Less than 20 minutes
        print(f"\n🟢 SYSTEM STATUS: ACTIVE ✅")
    else:
        print(f"\n🟡 SYSTEM STATUS: Check if running ⚠️")

if __name__ == "__main__":
    # Change to script directory
    script_dir = Path(__file__).parent
    import os
    os.chdir(script_dir)
    main()