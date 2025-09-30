#!/usr/bin/env python3
"""
SMC Signals Application Launcher
Automatically starts the scheduler service and Streamlit dashboard.
"""
import os
import sys
import time
import subprocess
import signal
from pathlib import Path

def start_application():
    """Start the complete SMC Signals application."""
    
    print("🚀 Starting SMC Signals Application...")
    print("🧪 TESTING MODE: 3-minute execution cycles")
    print("=" * 50)
    
    # Change to the script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    scheduler_process = None
    streamlit_process = None
    
    try:
        # 1. Start the scheduler service
        print("📡 Starting signal generation service...")
        scheduler_process = subprocess.Popen([
            sys.executable, "scheduler_service.py", "start"
        ])
        
        # Wait a moment for service to start
        time.sleep(3)
        
        # 2. Start the Streamlit dashboard
        print("🌐 Starting dashboard...")
        print("Dashboard will be available at: http://localhost:8501")
        print("=" * 50)
        
        streamlit_process = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "streamlit_app.py"
        ])
        
        # Wait for Streamlit to start
        streamlit_process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 Shutting down SMC Signals...")
        
    finally:
        # Clean shutdown
        if scheduler_process:
            print("⏹️ Stopping signal generation service...")
            subprocess.run([sys.executable, "scheduler_service.py", "stop"])
            time.sleep(2)
            
        if streamlit_process and streamlit_process.poll() is None:
            print("⏹️ Stopping dashboard...")
            streamlit_process.terminate()
            
        print("✅ SMC Signals stopped.")

if __name__ == "__main__":
    start_application()