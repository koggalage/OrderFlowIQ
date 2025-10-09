#!/usr/bin/env python3
"""
Standalone SMC Signals Scheduler Service
Runs independently as a background service to generate DAY signals every 30 minutes.
"""
import os
import sys
import time
import signal
import threading
from pathlib import Path
from datetime import datetime

# Add the project root to Python path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from smc_signals.config import Settings
from smc_signals.scheduler.scheduler import SignalScheduler
from smc_signals.utils.logging import setup_logger

class SchedulerService:
    """Standalone scheduler service that runs continuously."""
    
    def __init__(self):
        self.config = Settings()
        self.scheduler = None
        self.running = False
        self.logger = setup_logger(__name__)
        
        # Service control files
        self.pid_file = Path("scheduler_service.pid")
        self.stop_file = Path("scheduler_service.stop")
        
    def start(self):
        """Start the scheduler service."""
        try:
            # Check if already running
            if self.is_running():
                self.logger.warning("Scheduler service is already running")
                return False
            
            # Clean up old stop file
            if self.stop_file.exists():
                self.stop_file.unlink()
            
            # Write PID file
            with open(self.pid_file, 'w') as f:
                f.write(str(os.getpid()))
            
            self.logger.info("🚀 Starting SMC Signals Scheduler Service")
            self.logger.info("📅 DAY TRADING MODE: Schedule every 30 minutes (0, 30)")
            
            # Initialize and start scheduler
            self.scheduler = SignalScheduler(self.config)
            self.running = True
            
            # Setup signal handlers for graceful shutdown
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
            
            # Start the scheduler
            self.scheduler.start()
            
            self.logger.info("✅ Scheduler service started successfully")
            
            # Keep the service running
            self._run_service_loop()
            
        except Exception as e:
            self.logger.error(f"❌ Failed to start scheduler service: {e}")
            self.cleanup()
            return False
    
    def _run_service_loop(self):
        """Main service loop - keeps the service alive."""
        try:
            while self.running:
                # Check for stop signal
                if self.stop_file.exists():
                    self.logger.info("🛑 Stop signal received")
                    break
                
                # Sleep for a short interval
                time.sleep(5)
                
        except KeyboardInterrupt:
            self.logger.info("🛑 Service interrupted by user")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the scheduler service."""
        try:
            self.logger.info("🛑 Stopping scheduler service...")
            self.running = False
            
            if self.scheduler:
                self.scheduler.stop()
            
            self.cleanup()
            self.logger.info("✅ Scheduler service stopped")
            
        except Exception as e:
            self.logger.error(f"❌ Error stopping service: {e}")
            self.cleanup()
    
    def cleanup(self):
        """Clean up service files."""
        try:
            if self.pid_file.exists():
                self.pid_file.unlink()
            if self.stop_file.exists():
                self.stop_file.unlink()
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
    
    def is_running(self):
        """Check if the service is already running."""
        if not self.pid_file.exists():
            return False
        
        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            # Check if process is still running
            try:
                os.kill(pid, 0)  # This will raise an exception if process doesn't exist
                return True
            except OSError:
                # Process doesn't exist, remove stale PID file
                self.pid_file.unlink()
                return False
                
        except (ValueError, FileNotFoundError):
            return False
    
    def _signal_handler(self, signum, frame):
        """Handle system signals for graceful shutdown."""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False

def send_stop_signal():
    """Send stop signal to the running service."""
    stop_file = Path("scheduler_service.stop")
    stop_file.touch()
    print("Stop signal sent to scheduler service")

def get_service_status():
    """Get the current status of the scheduler service."""
    service = SchedulerService()
    if service.is_running():
        return "running"
    else:
        return "stopped"

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="SMC Signals Scheduler Service")
    parser.add_argument("action", choices=["start", "stop", "status"], 
                       help="Action to perform")
    
    args = parser.parse_args()
    
    if args.action == "start":
        service = SchedulerService()
        service.start()
    elif args.action == "stop":
        send_stop_signal()
    elif args.action == "status":
        status = get_service_status()
        print(f"Scheduler service: {status}")