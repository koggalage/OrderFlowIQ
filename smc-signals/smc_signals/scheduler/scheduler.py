import os
import sys
import json
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import threading

try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from smc_signals.config import Settings
from smc_signals.cli.score import generate_signals
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.utils.logging import setup_logger

class SignalScheduler:
    """Automated signal generation scheduler using APScheduler."""
    
    def __init__(self, config: Settings):
        self.config = config
        self.scheduler = BackgroundScheduler()
        self._running = False
        self.lock_file = Path("scheduler.lock")
        self.run_logs_file = Path("run_logs.json")
        self.logger = self._setup_logger()
        
        # Setup signal generation job with cron trigger
        # FOR TESTING: Runs every 3 minutes
        self.scheduler.add_job(
            self.run_signal_generation,
            CronTrigger(minute="*/3"),
            timezone=pytz.timezone('Asia/Singapore'),
            max_instances=1,
            coalesce=True,
            id='signal_generation'
        )
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for the scheduler."""
        setup_logger(__name__)
        return logging.getLogger(__name__)
    
    def _acquire_lock(self) -> bool:
        """Acquire a lock file to prevent multiple instances."""
        try:
            if self.lock_file.exists():
                # Check if the process is still running
                try:
                    with open(self.lock_file, 'r') as f:
                        pid = int(f.read().strip())
                    
                    # On Windows, we can't easily check if a PID is running
                    # So we'll assume the lock is valid for a short time
                    if HAS_FCNTL:
                        # Unix-like systems
                        os.kill(pid, 0)  # This will raise an exception if process doesn't exist
                        self.logger.warning(f"Another scheduler instance is running (PID: {pid})")
                        return False
                    else:
                        # Windows - check file age as a simple heuristic
                        lock_age = time.time() - self.lock_file.stat().st_mtime
                        if lock_age < 300:  # 5 minutes
                            self.logger.warning(f"Lock file exists and is recent (PID: {pid})")
                            return False
                        else:
                            self.logger.info(f"Stale lock file found, removing (PID: {pid})")
                            self.lock_file.unlink()
                
                except (OSError, ProcessLookupError, ValueError):
                    # Process doesn't exist, remove stale lock file
                    self.logger.info("Removing stale lock file")
                    self.lock_file.unlink()
            
            # Create new lock file
            with open(self.lock_file, 'w') as f:
                f.write(str(os.getpid()))
            
            if HAS_FCNTL:
                # On Unix systems, try to lock the file
                try:
                    with open(self.lock_file, 'r') as f:
                        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    self.logger.warning("Could not acquire file lock")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error acquiring lock: {e}")
            return False
    
    def _release_lock(self):
        """Release the lock file."""
        try:
            if self.lock_file.exists():
                self.lock_file.unlink()
                self.logger.info("Lock file released")
        except Exception as e:
            self.logger.error(f"Error releasing lock: {e}")
    
    def _log_run(self, status: str, message: str, duration: Optional[float] = None, signals_generated: int = 0):
        """Log the execution details to JSON file."""
        try:
            # Load existing logs
            logs = []
            if self.run_logs_file.exists():
                try:
                    with open(self.run_logs_file, 'r') as f:
                        logs = json.load(f)
                except json.JSONDecodeError:
                    logs = []
            
            # Add new log entry
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "status": status,
                "message": message,
                "duration": duration,
                "signals_generated": signals_generated
            }
            
            logs.append(log_entry)
            
            # Keep only last 100 entries
            logs = logs[-100:]
            
            # Save back to file
            with open(self.run_logs_file, 'w') as f:
                json.dump(logs, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error logging run details: {e}")
    
    def run_signal_generation(self):
        """Run the signal generation pipeline."""
        if not self._acquire_lock():
            self.logger.warning("Could not acquire lock, skipping this run")
            return
        
        start_time = time.time()
        signals_generated = 0
        
        try:
            self.logger.info("Starting signal generation pipeline")
            
            # Generate signals
            signals_list = generate_signals(
                symbols=self.config.symbols,
                lookback_days=self.config.data_lookback_days,
                min_confidence=60.0,
                max_signals=50,
                save_to_db=True,
                quiet=True
            )
            signals_generated = len(signals_list)
            
            self.logger.info(f"Generated {signals_generated} signals")
            
            # Send Telegram notifications for new signals
            if signals_generated > 0 and self.config.telegram_enabled:
                try:
                    notifier = TelegramNotifier(
                        self.config.telegram_bot_token,
                        self.config.telegram_recipients
                    )
                    
                    for signal in signals_list:
                        message = f"""
🚨 NEW SIGNAL ALERT 🚨

Symbol: {signal['symbol']}
Signal: {signal['signal_type'].upper()}
Confidence: {signal['confidence']:.1%}
Price: {signal['price']:.4f}
Time: {signal['timestamp']}

#SMCSignals #{signal['symbol']} #{signal['signal_type'].upper()}
                        """.strip()
                        
                        notifier.send_message(message)
                        time.sleep(1)  # Rate limiting
                    
                    self.logger.info(f"Sent {signals_generated} Telegram notifications")
                    
                except Exception as e:
                    self.logger.error(f"Error sending Telegram notifications: {e}")
            
            duration = time.time() - start_time
            self._log_run("success", f"Generated {signals_generated} signals", duration, signals_generated)
            self.logger.info(f"Signal generation completed in {duration:.1f} seconds")
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"Error in signal generation: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            self._log_run("error", error_msg, duration, signals_generated)
            
        finally:
            self._release_lock()
    
    def start(self):
        """Start the scheduler."""
        try:
            if self._running:
                self.logger.warning("Scheduler is already running")
                return True
                
            self.logger.info("Starting SMC Signals Scheduler")
            self.logger.info("🧪 TESTING MODE: Schedule every 3 minutes")
            
            # Start the background scheduler
            self.scheduler.start()
            self._running = True
            
            # Run once immediately for testing (in a separate thread to avoid blocking)
            def initial_run():
                time.sleep(2)  # Small delay to ensure scheduler is fully started
                self.logger.info("Running initial signal generation...")
                self.run_signal_generation()
            
            threading.Thread(target=initial_run, daemon=True).start()
            
            self.logger.info("Scheduler started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting scheduler: {e}")
            self._running = False
            return False
    
    def stop(self):
        """Stop the scheduler and cleanup."""
        try:
            self.logger.info("Stopping scheduler...")
            if self.scheduler.running:
                self.scheduler.shutdown(wait=False)
            self._running = False
            self._release_lock()
            self.logger.info("Scheduler stopped")
            return True
        except Exception as e:
            self.logger.error(f"Error stopping scheduler: {e}")
            return False
    
    def is_running(self):
        """Check if scheduler is running."""
        return self._running and self.scheduler.running

# Global scheduler instance
_scheduler_instance: Optional[SignalScheduler] = None

def start_scheduler():
    """Start the global scheduler instance."""
    global _scheduler_instance
    
    if _scheduler_instance is not None and _scheduler_instance.is_running():
        print("Scheduler is already running")
        return True
    
    try:
        config = Settings()
        _scheduler_instance = SignalScheduler(config)
        return _scheduler_instance.start()
    except Exception as e:
        print(f"Error starting scheduler: {e}")
        _scheduler_instance = None
        return False

def stop_scheduler():
    """Stop the global scheduler instance."""
    global _scheduler_instance
    
    if _scheduler_instance is None:
        print("No scheduler instance to stop")
        return True
    
    try:
        result = _scheduler_instance.stop()
        _scheduler_instance = None
        return result
    except Exception as e:
        print(f"Error stopping scheduler: {e}")
        return False

def is_scheduler_running():
    """Check if scheduler is running."""
    global _scheduler_instance
    return _scheduler_instance is not None and _scheduler_instance.is_running()
    
    if _scheduler_instance is None:
        print("No scheduler instance to stop")
        return
    
    try:
        _scheduler_instance.stop()
        _scheduler_instance = None
        print("Scheduler stopped successfully")
    except Exception as e:
        print(f"Error stopping scheduler: {e}")

def is_scheduler_running() -> bool:
    """Check if the scheduler is currently running."""
    lock_file = Path("scheduler.lock")
    return lock_file.exists()