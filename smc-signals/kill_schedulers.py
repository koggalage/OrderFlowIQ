#!/usr/bin/env python3
"""Kill all scheduler processes and check for running jobs"""

import os
import sys
import signal
import psutil
from pathlib import Path

def main():
    print("🔍 CHECKING FOR SCHEDULER PROCESSES")
    print("=" * 50)
    
    # Check for PID files
    pid_files = [
        "scheduler_service.pid",
        "scheduler.lock", 
        "scheduler_scalp.lock",
        "scheduler_swing.lock",
        "scheduler_day.lock"
    ]
    
    for pid_file in pid_files:
        if Path(pid_file).exists():
            print(f"📄 Found: {pid_file}")
            try:
                Path(pid_file).unlink()
                print(f"   ✅ Deleted: {pid_file}")
            except:
                print(f"   ❌ Failed to delete: {pid_file}")
        else:
            print(f"📄 Not found: {pid_file}")
    
    print("\n🔍 CHECKING PYTHON PROCESSES")
    print("-" * 30)
    
    # Get all Python processes
    python_processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if 'python' in proc.info['name'].lower():
                cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
                if any(keyword in cmdline.lower() for keyword in ['scheduler', 'streamlit', 'smc_signals']):
                    python_processes.append((proc.info['pid'], proc.info['name'], cmdline))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    if python_processes:
        print(f"Found {len(python_processes)} relevant Python processes:")
        for pid, name, cmdline in python_processes:
            print(f"  PID {pid}: {name}")
            print(f"    CMD: {cmdline[:100]}...")
            
            # Kill scheduler processes
            if 'scheduler' in cmdline.lower():
                try:
                    os.kill(pid, signal.SIGTERM)
                    print(f"    🔴 KILLED scheduler process {pid}")
                except:
                    print(f"    ❌ Failed to kill process {pid}")
    else:
        print("No relevant Python processes found")
    
    print("\n✅ CLEANUP COMPLETE")
    print("All scheduler processes should be stopped.")
    print("\nTo restart with DAY-only mode:")
    print("python scheduler_service.py start")

if __name__ == "__main__":
    main()