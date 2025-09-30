#!/usr/bin/env python3
"""
SMC Signals Execution Monitor
Shows real-time execution status and recent activity
"""

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
import os

def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def load_logs():
    """Load execution logs"""
    try:
        with open('run_logs.json', 'r') as f:
            logs = json.load(f)
        return logs[-20:]  # Last 20 entries
    except Exception as e:
        return []

def format_timestamp(ts_str):
    """Format timestamp for display"""
    try:
        dt = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
        return dt.strftime('%H:%M:%S')
    except:
        return ts_str

def get_next_execution_time():
    """Calculate next execution time (every 3 minutes for testing)"""
    now = datetime.now()
    current_minute = now.minute
    
    # Find next execution minute (every 3 minutes: 0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45, 48, 51, 54, 57)
    next_minute = ((current_minute // 3) + 1) * 3
    
    if next_minute >= 60:
        # Next execution is in the next hour
        next_execution = now.replace(hour=now.hour + 1, minute=0, second=0, microsecond=0)
    else:
        next_execution = now.replace(minute=next_minute, second=0, microsecond=0)
    
    return next_execution

def display_status():
    """Display current execution status"""
    clear_screen()
    
    print("🚀 SMC SIGNALS - EXECUTION MONITOR")
    print("=" * 50)
    
    # Current time
    now = datetime.now()
    print(f"⏰ Current Time: {now.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Next execution
    next_exec = get_next_execution_time()
    time_until = next_exec - now
    minutes_until = int(time_until.total_seconds() / 60)
    seconds_until = int(time_until.total_seconds() % 60)
    
    print(f"📅 Next Execution: {next_exec.strftime('%H:%M:%S')} (in {minutes_until}m {seconds_until}s)")
    print()
    
    # Load recent logs
    logs = load_logs()
    
    if not logs:
        print("❌ No execution logs found")
        return
    
    # Summary stats
    total_executions = len(logs)
    successful = len([log for log in logs if log.get('status') == 'success'])
    total_signals = sum(log.get('signals_generated', 0) for log in logs)
    
    print(f"📊 EXECUTION SUMMARY (Last 20 runs)")
    print(f"   Total Executions: {total_executions}")
    print(f"   Successful: {successful}")
    print(f"   Total Signals Generated: {total_signals}")
    print()
    
    # Recent executions
    print("📝 RECENT EXECUTIONS:")
    print("-" * 50)
    print(f"{'Time':<8} {'Status':<8} {'Signals':<8} {'Duration':<8} {'Message'}")
    print("-" * 50)
    
    for log in logs[-10:]:  # Last 10 executions
        time_str = format_timestamp(log.get('timestamp', ''))
        status = log.get('status', 'unknown')
        signals = log.get('signals_generated', 0)
        duration = f"{log.get('duration', 0):.1f}s"
        message = log.get('message', '')[:30]
        
        status_icon = "✅" if status == "success" else "❌"
        status_display = f"{status_icon} {status}"
        
        print(f"{time_str:<8} {status_display:<12} {signals:<8} {duration:<8} {message}")
    
    print("-" * 50)
    print()
    
    # Live data status
    if logs:
        latest = logs[-1]
        latest_time = datetime.fromisoformat(latest.get('timestamp', '').replace('Z', '+00:00'))
        time_since = now - latest_time.replace(tzinfo=None)
        
        if time_since.total_seconds() < 300:  # Less than 5 minutes ago
            print("🟢 System Status: ACTIVE (Recent execution detected)")
        else:
            print("🟡 System Status: WAITING (Next execution pending)")
    
    print(f"\n💡 🧪 TESTING MODE: System runs every 3 minutes")
    print(f"📱 Dashboard available at: http://localhost:8511")

def main():
    """Main monitoring loop"""
    print("Starting SMC Signals Monitor...")
    print("Press Ctrl+C to exit")
    time.sleep(2)
    
    try:
        while True:
            display_status()
            time.sleep(10)  # Update every 10 seconds
    except KeyboardInterrupt:
        print("\n\n👋 Monitor stopped by user")

if __name__ == "__main__":
    # Change to the correct directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    main()