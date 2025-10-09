#!/usr/bin/env python3
"""
Start Streamlit Dashboard
Simple script to start the dashboard with proper configuration.
"""

import subprocess
import sys
import os
from pathlib import Path

def start_dashboard():
    """Start the Streamlit dashboard."""
    print("🚀 STARTING ORDERFLOWIQ DASHBOARD")
    print("=" * 40)
    
    # Set the correct working directory
    script_dir = Path(__file__).parent
    streamlit_app = script_dir / "streamlit_app.py"
    
    if not streamlit_app.exists():
        print(f"❌ Error: streamlit_app.py not found at {streamlit_app}")
        return False
    
    print(f"📂 Working directory: {script_dir}")
    print(f"📄 Streamlit app: {streamlit_app}")
    print("🌐 Starting on http://localhost:8522")
    print("-" * 40)
    
    try:
        # Change to the correct directory
        os.chdir(script_dir)
        
        # Start Streamlit
        cmd = [
            sys.executable, "-m", "streamlit", "run", 
            "streamlit_app.py", 
            "--server.port", "8522",
            "--server.address", "localhost"
        ]
        
        print(f"Running command: {' '.join(cmd)}")
        print("\n✨ Starting Streamlit...")
        print("   Press Ctrl+C to stop the dashboard")
        print("   Dashboard will be available at: http://localhost:8522")
        print("=" * 40)
        
        # Run Streamlit
        subprocess.run(cmd, check=True)
        
    except KeyboardInterrupt:
        print("\n\n🛑 Dashboard stopped by user")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error starting Streamlit: {e}")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    start_dashboard()