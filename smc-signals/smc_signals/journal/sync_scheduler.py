"""Journal sync scheduler for periodic trade status updates."""

import time
import schedule
from datetime import datetime, timezone
from typing import Optional
import threading

from smc_signals.journal.journal_manager import get_journal_manager
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


class JournalSyncScheduler:
    """Scheduler for periodic journal sync operations."""
    
    def __init__(self):
        """Initialize the journal sync scheduler."""
        self.journal_manager = get_journal_manager()
        self.running = False
        self.thread: Optional[threading.Thread] = None
    
    def sync_trades(self):
        """Sync all open trades with OANDA."""
        try:
            logger.info("🔄 Starting journal sync...")
            
            # Get journal manager
            if not self.journal_manager:
                logger.error("Journal manager not available")
                return
            
            # Sync all open trades
            synced_count = self.journal_manager.sync_all_open_trades()
            
            if synced_count > 0:
                logger.info(f"✅ Journal sync completed - {synced_count} trades updated")
            else:
                logger.info("✅ Journal sync completed - no updates needed")
                
        except Exception as e:
            logger.error(f"❌ Journal sync failed: {e}")
    
    def start(self):
        """Start the journal sync scheduler."""
        if self.running:
            logger.warning("Journal sync scheduler is already running")
            return
        
        # Schedule sync every 15 minutes
        schedule.every(15).minutes.do(self.sync_trades)
        
        # Run initial sync
        logger.info("🚀 Starting journal sync scheduler (every 15 minutes)")
        self.sync_trades()
        
        self.running = True
        
        # Start scheduler thread
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        
        logger.info("✅ Journal sync scheduler started")
    
    def stop(self):
        """Stop the journal sync scheduler."""
        if not self.running:
            return
        
        self.running = False
        schedule.clear()
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        
        logger.info("⏹️ Journal sync scheduler stopped")
    
    def _run_scheduler(self):
        """Run the scheduler in a separate thread."""
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                time.sleep(60)  # Wait longer on error
    
    def is_running(self) -> bool:
        """Check if the scheduler is running."""
        return self.running


# Global scheduler instance
_journal_scheduler: Optional[JournalSyncScheduler] = None


def get_journal_scheduler() -> JournalSyncScheduler:
    """Get the global journal scheduler instance."""
    global _journal_scheduler
    if _journal_scheduler is None:
        _journal_scheduler = JournalSyncScheduler()
    return _journal_scheduler


def start_journal_scheduler():
    """Start the global journal scheduler."""
    scheduler = get_journal_scheduler()
    scheduler.start()


def stop_journal_scheduler():
    """Stop the global journal scheduler."""
    scheduler = get_journal_scheduler()
    scheduler.stop()


if __name__ == "__main__":
    # For testing
    import signal
    import sys
    
    def signal_handler(sig, frame):
        print("\n🛑 Stopping journal scheduler...")
        stop_journal_scheduler()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    print("🚀 Starting journal sync scheduler...")
    start_journal_scheduler()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass