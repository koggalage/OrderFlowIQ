#!/usr/bin/env python3
"""
Start both Streamlit dashboard and scheduler service.
This script ensures both services run together.
"""

import subprocess
import sys
import os
import time
import signal
from pathlib import Path

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully"""
    print(f"\n🛑 Received signal {signum}, shutting down services...")
    
    # Stop scheduler service
    try:
        subprocess.run([sys.executable, "scheduler_service.py", "stop"], 
                      cwd=os.getcwd(), timeout=10)
        print("✅ Scheduler service stopped")
    except:
        print("⚠️ Could not stop scheduler service cleanly")
    
    sys.exit(0)

def main():
    """Start both services"""
    print("🚀 Starting SMC Signals Services...")
    
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Change to the correct directory
    script_dir = Path(__file__).parent.absolute()
    os.chdir(script_dir)
    
    print(f"📁 Working directory: {os.getcwd()}")
    
    # Start scheduler service in background
    print("🔄 Starting scheduler service...")
    scheduler_process = subprocess.Popen(
        [sys.executable, "scheduler_service.py", "start"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Give scheduler time to start
    time.sleep(3)
    
    # Check if scheduler started successfully
    if scheduler_process.poll() is None:
        print("✅ Scheduler service started successfully")
    else:
        stdout, stderr = scheduler_process.communicate()
        print(f"❌ Scheduler failed to start:")
        print(f"STDOUT: {stdout}")
        print(f"STDERR: {stderr}")
        return 1
    
    # Start Streamlit dashboard
    print("🌐 Starting Streamlit dashboard...")
    try:
        # Find available port
        ports_to_try = [8511, 8512, 8513, 8514, 8515]
        
        for port in ports_to_try:
            try:
                print(f"🔍 Trying port {port}...")
                streamlit_process = subprocess.Popen(
                    [sys.executable, "-m", "streamlit", "run", "streamlit_app.py", 
                     "--server.port", str(port), "--server.headless", "true"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                # Give Streamlit time to start
                time.sleep(5)
                
                if streamlit_process.poll() is None:
                    print(f"✅ Streamlit dashboard started on port {port}")
                    print(f"🌐 Dashboard URL: http://localhost:{port}")
                    break
                else:
                    stdout, stderr = streamlit_process.communicate()
                    print(f"❌ Port {port} failed: {stderr}")
                    continue
                    
            except Exception as e:
                print(f"❌ Error starting on port {port}: {e}")
                continue
        else:
            print("❌ Could not start Streamlit on any port")
            return 1
        
        print("\n🎉 Both services are now running!")
        print("📊 Access your dashboard at the URL above")
        print("🔄 Scheduler runs every 3 minutes (testing mode)")
        print("💡 Press Ctrl+C to stop both services")
        
        # Keep the script running and monitor processes
        try:
            while True:
                # Check if processes are still running
                if scheduler_process.poll() is not None:
                    print("⚠️ Scheduler service stopped unexpectedly")
                    break
                if streamlit_process.poll() is not None:
                    print("⚠️ Streamlit dashboard stopped unexpectedly")
                    break
                
                time.sleep(30)  # Check every 30 seconds
                
        except KeyboardInterrupt:
            signal_handler(signal.SIGINT, None)
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())