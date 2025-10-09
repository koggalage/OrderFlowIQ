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
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.day.generator import DaySignalGenerator
from smc_signals.storage.database import DatabaseManager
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
        
        # SWING signal generation DISABLED - DAY trading focus only
        # self.scheduler.add_job(
        #     self.run_swing_signal_generation,
        #     CronTrigger(minute="0,15,30,45"),
        #     timezone=pytz.timezone('Asia/Singapore'),
        #     max_instances=1,
        #     coalesce=True,
        #     id='swing_signal_generation'
        # )
        
        # SCALP signal generation - Every 15 minutes (0, 15, 30, 45) for frequent scalping opportunities
        self.scheduler.add_job(
            self.run_scalp_signal_generation,
            CronTrigger(minute="0,15,30,45"),
            timezone=pytz.timezone('Asia/Singapore'),
            max_instances=1,
            coalesce=True,
            id='scalp_signal_generation'
        )
        
        # Setup DAY signal generation job with cron trigger
        # PRODUCTION: Runs every hour at minute 0 for regular day trading signals
        self.scheduler.add_job(
            self.run_day_signal_generation,
            CronTrigger(minute="0"),
            timezone=pytz.timezone('Asia/Singapore'),
            max_instances=1,
            coalesce=True,
            id='day_signal_generation'
        )
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for the scheduler."""
        setup_logger(__name__)
        return logging.getLogger(__name__)
    
    def _acquire_lock(self, pipeline_type: str = "default") -> bool:
        """Acquire a lock file to prevent multiple instances of the same pipeline."""
        lock_file = Path(f"scheduler_{pipeline_type}.lock")
        
        try:
            if lock_file.exists():
                # Check if the process is still running
                try:
                    with open(lock_file, 'r') as f:
                        pid = int(f.read().strip())
                    
                    # On Windows, we can't easily check if a PID is running
                    # So we'll assume the lock is valid for a short time
                    if HAS_FCNTL:
                        # Unix-like systems
                        os.kill(pid, 0)  # This will raise an exception if process doesn't exist
                        self.logger.warning(f"Another {pipeline_type} scheduler instance is running (PID: {pid})")
                        return False
                    else:
                        # Windows - check file age as a simple heuristic
                        lock_age = time.time() - lock_file.stat().st_mtime
                        if lock_age < 300:  # 5 minutes
                            self.logger.warning(f"{pipeline_type} lock file exists and is recent (PID: {pid})")
                            return False
                        else:
                            self.logger.info(f"Stale {pipeline_type} lock file found, removing (PID: {pid})")
                            lock_file.unlink()
                
                except (OSError, ProcessLookupError, ValueError):
                    # Process doesn't exist, remove stale lock file
                    self.logger.info(f"Removing stale {pipeline_type} lock file")
                    lock_file.unlink()
            
            # Create new lock file
            with open(lock_file, 'w') as f:
                f.write(str(os.getpid()))
            
            if HAS_FCNTL:
                # On Unix systems, try to lock the file
                try:
                    with open(lock_file, 'r') as f:
                        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    self.logger.warning(f"Could not acquire {pipeline_type} file lock")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error acquiring {pipeline_type} lock: {e}")
            return False
    
    def _release_lock(self, pipeline_type: str = "default"):
        """Release the lock file for a specific pipeline."""
        lock_file = Path(f"scheduler_{pipeline_type}.lock")
        
        try:
            if lock_file.exists():
                lock_file.unlink()
                self.logger.info(f"{pipeline_type} lock file released")
        except Exception as e:
            self.logger.error(f"Error releasing {pipeline_type} lock: {e}")
    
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
    
    def _log_run_details(self, pipeline_type: str, signals_generated: int, duration: float):
        """Log run details for specific pipeline type."""
        status = "success" if signals_generated >= 0 else "error"
        message = f"{pipeline_type} pipeline generated {signals_generated} signals"
        self._log_run(status, message, duration, signals_generated)
    
    def run_swing_signal_generation(self):
        """SWING signal generation DISABLED - DAY trading focus only."""
        self.logger.info("SWING signal generation disabled. Only DAY trading signals are active.")
        return
    
    def run_scalp_signal_generation(self):
        """Run the SCALP signal generation pipeline (1H context/15m execution)."""
        if not self._acquire_lock("scalp"):
            self.logger.warning("Could not acquire SCALP lock, skipping this run")
            return
        
        start_time = time.time()
        signals_generated = 0
        
        try:
            self.logger.info("Starting SCALP signal generation pipeline")
            
            # Generate SCALP signals using new pipeline
            scalp_generator = ScalpSignalGenerator(self.config)
            signals_list = scalp_generator.generate_signals(
                symbols=self.config.symbols,
                min_confidence=0.65  # Lower threshold for scalping
            )
            
            # Save SCALP signals to database
            if signals_list:
                db = DatabaseManager(self.config.db_path)
                signal_ids = db.save_signals(signals_list)
                signals_generated = len(signal_ids)
                self.logger.info(f"Saved {signals_generated} SCALP signals to database")
                
                # Send SCALP-specific Telegram notifications ONLY for NEW signals
                if self.config.telegram_enabled and signal_ids:
                    # Filter signals to only include the new ones that were actually saved
                    new_signals = signals_list[:len(signal_ids)]  # Only the new signals
                    self._send_scalp_telegram_notifications(new_signals)
                    self.logger.info(f"Sent SCALP notifications for {len(new_signals)} NEW signals")
                elif not signal_ids:
                    self.logger.info("No new SCALP signals to notify - all signals already exist")
            
        except Exception as e:
            self.logger.error(f"Error in SCALP signal generation: {e}")
        finally:
            self._release_lock("scalp")
            duration = time.time() - start_time
            self.logger.info(f"SCALP signal generation completed in {duration:.1f}s")
    
    def run_day_signal_generation(self):
        """Run the DAY signal generation pipeline (4H context/1H execution)."""
        if not self._acquire_lock("day"):
            self.logger.warning("Could not acquire DAY lock, skipping this run")
            return
        
        start_time = time.time()
        signals_generated = 0
        
        try:
            self.logger.info("Starting DAY signal generation pipeline")
            
            # Generate DAY signals using new pipeline
            day_generator = DaySignalGenerator(self.config)
            signals_list = day_generator.generate_signals(
                symbols=self.config.symbols,
                min_confidence=0.70  # Higher threshold for day trading
            )
            
            # Save DAY signals to database
            if signals_list:
                db = DatabaseManager(self.config.db_path)
                signal_ids = db.save_signals(signals_list)
                signals_generated = len(signal_ids)
                self.logger.info(f"Saved {signals_generated} DAY signals to database")
                
                # Send DAY-specific Telegram notifications ONLY for NEW signals
                if self.config.telegram_enabled and signal_ids:
                    # Filter signals to only include the new ones that were actually saved
                    new_signals = signals_list[:len(signal_ids)]  # Only the new signals
                    self._send_day_telegram_notifications(new_signals)
                    self.logger.info(f"Sent DAY notifications for {len(new_signals)} NEW signals")
                elif not signal_ids:
                    self.logger.info("No new DAY signals to notify - all signals already exist")
            
        except Exception as e:
            self.logger.error(f"Error in DAY signal generation: {e}")
        finally:
            duration = time.time() - start_time
            self._log_run_details("DAY", signals_generated, duration)
            self._release_lock("day")
    
    def run_signal_generation(self):
        """Legacy method - DISABLED for DAY trading focus only."""
        self.logger.info("Legacy signal generation method called - redirecting to DAY trading only")
        # All signal generation now handled by dedicated DAY signal generation
        # SWING/SCALP generation disabled for exclusive DAY trading focus
        return
    
    def _send_telegram_notifications(self, signals_list: list, signal_type: str):
        """Send Telegram notifications for signals with proper formatting."""
        try:
            notifier = TelegramNotifier(
                self.config.telegram_bot_token,
                self.config.telegram_recipients
            )
            
            for signal in signals_list:
                # Format message with signal type tag
                direction = signal.get('direction', 'N/A')
                symbol = signal.get('symbol', 'N/A')
                entry = signal.get('entry_price', 0)
                sl = signal.get('stop_loss', 0)
                tp = signal.get('take_profit', 0)
                rr = signal.get('risk_reward', 0)
                confidence = signal.get('confidence', 0)
                pattern = signal.get('pattern', '')
                timeframe = signal.get('timeframe', '')
                
                singapore_tz = pytz.timezone('Asia/Singapore')
                timestamp = datetime.now(singapore_tz).strftime('%Y-%m-%d %H:%M:%S SGT')
                
                message = f"""
🚨 [{signal_type}] NEW SIGNAL ALERT 🚨

Symbol: {symbol}
Side: {direction}
Entry: {entry:.5f}
Stop Loss: {sl:.5f}
Take Profit: {tp:.5f}
Risk:Reward: 1:{rr:.1f}
Confidence: {confidence:.1f}%"""
                
                if pattern:
                    message += f"\nPattern: {pattern}"
                if timeframe:
                    message += f"\nTimeframe: {timeframe}"
                
                message += f"\nTime: {timestamp}"
                message += f"\n\n#{signal_type}Signals #{symbol.replace('=X', '').replace('=F', '')} #{direction}"
                
                notifier.send_message(message.strip())
                time.sleep(1)  # Rate limiting
            
            self.logger.info(f"Sent {len(signals_list)} {signal_type} Telegram notifications")
            
        except Exception as e:
            self.logger.error(f"Error sending {signal_type} Telegram notifications: {e}")
    
    def _log_execution(self, signal_type, duration, signals_generated, status):
        """Log execution metrics for monitoring."""
        execution_log = {
            "timestamp": datetime.now().isoformat(),
            "signal_type": signal_type,
            "duration": duration,
            "signals_generated": signals_generated,
            "status": status
        }
        self.logger.info(f"Execution logged: {execution_log}")
    
    def _send_scalp_telegram_notifications(self, signals_list: list):
        """Send SCALP-specific Telegram notifications using the dedicated SCALP bot."""
        try:
            # Create a custom config for SCALP bot
            from smc_signals.config import Settings
            scalp_config = Settings()
            scalp_config.telegram_scalp_bot_token = "8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0"
            scalp_config.telegram_scalp_recipients = ["-4863036254"]
            
            # Use SCALP-specific telegram settings
            notifier = TelegramNotifier(config=scalp_config, signal_type="SCALP")
            
            # Send SCALP summary notification
            notifier.send_scalp_summary(signals_list)
            
            self.logger.info(f"Sent SCALP Telegram summary for {len(signals_list)} signals")
            
        except Exception as e:
            self.logger.error(f"Error sending SCALP Telegram notifications: {e}")

    def _send_day_telegram_notifications(self, signals_list: list):
        """Send DAY-specific Telegram notifications using the dedicated DAY bot."""
        try:
            # Use DAY-specific telegram settings
            notifier = TelegramNotifier(
                signal_type="DAY"  # This will use DAY bot configuration
            )
            
            # Send DAY summary notification
            notifier.send_day_summary(signals_list)
            
            self.logger.info(f"Sent DAY Telegram summary for {len(signals_list)} signals")
            
        except Exception as e:
            self.logger.error(f"Error sending DAY Telegram notifications: {e}")
            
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
            self.logger.info("📅 DAY TRADING MODE: Schedule every 30 minutes (0, 30)")
            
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