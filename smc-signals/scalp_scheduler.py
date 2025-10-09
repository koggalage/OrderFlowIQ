"""
Scalping Signal Scheduler - Runs every 30 seconds
Real-time scalping signal detection with OANDA data
"""
import time
import threading
from datetime import datetime, timedelta
import pytz
from pathlib import Path
import json
from typing import Dict, Any, List
import signal
import sys

from smc_signals.config import get_settings
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.storage.database import DatabaseManager
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.trading.auto_trading import AutoTradingManager
from smc_signals.utils.logging import setup_logger
from smc_signals.utils.deduplication import get_deduplication_manager

# Import journal scheduler
try:
    from smc_signals.journal.sync_scheduler import start_journal_scheduler, stop_journal_scheduler
    journal_available = True
except ImportError:
    journal_available = False
    start_journal_scheduler = None
    stop_journal_scheduler = None

logger = setup_logger(__name__)

class ScalpScheduler:
    """Scheduler for real-time scalping signals every 30 seconds."""
    
    def __init__(self):
        self.config = get_settings()
        self.db = DatabaseManager(Path(self.config.db_path))
        self.generator = ScalpSignalGenerator(self.config)
        self.notifier = TelegramNotifier(self.config, signal_type="SCALP")
        
        # Initialize auto-trading manager
        self.auto_trader = AutoTradingManager(self.config)
        
        # Initialize deduplication manager
        self.dedup_manager = get_deduplication_manager()
        
        self.running = False
        self.thread = None
        
        # Scalping symbols - focus on major pairs (Gold excluded due to margin constraints)
        self.symbols = [
            'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X',
            'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X'
        ]
        
        # Last signal cache to avoid duplicates
        self.last_signals = {}
        
        # Performance metrics
        self.stats = {
            'runs': 0,
            'signals_generated': 0,
            'notifications_sent': 0,
            'avg_runtime': 0.0,
            'last_run': None
        }
    
    def start(self):
        """Start the scalping scheduler."""
        if self.running:
            logger.warning("Scalping scheduler already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        
        # Start journal sync scheduler
        if start_journal_scheduler and journal_available:
            try:
                start_journal_scheduler()
                logger.info("📝 Journal sync scheduler started (every 15 minutes)")
            except Exception as e:
                logger.error(f"Failed to start journal scheduler: {e}")
        elif not journal_available:
            logger.warning("Journal scheduler not available - install missing dependencies")
        
        logger.info("🚀 Scalping scheduler started - signals every 30 seconds")
        logger.info(f"Monitoring symbols: {', '.join(self.symbols)}")
        logger.info(f"🤖 Auto-trading: {'✅ ENABLED' if self.auto_trader.enabled else '⚪ DISABLED'}")
        if self.auto_trader.enabled:
            account_status = self.auto_trader.get_account_status()
            if account_status:
                balance = account_status.get('available_balance', 0)
                logger.info(f"💰 Available balance: ${balance:,.2f}")
        
        # Setup graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def stop(self):
        """Stop the scalping scheduler."""
        self.running = False
        
        # Stop journal sync scheduler
        if stop_journal_scheduler and journal_available:
            try:
                stop_journal_scheduler()
                logger.info("📝 Journal sync scheduler stopped")
            except Exception as e:
                logger.error(f"Failed to stop journal scheduler: {e}")
        
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("✋ Scalping scheduler stopped")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()
        sys.exit(0)
    
    def _run_loop(self):
        """Main execution loop."""
        while self.running:
            try:
                start_time = time.time()
                
                # Generate scalping signals
                self._generate_signals()
                
                # Update performance stats
                runtime = time.time() - start_time
                self._update_stats(runtime)
                
                # Log performance
                if self.stats['runs'] % 10 == 0:  # Every 5 minutes
                    self._log_performance()
                
                # Sleep for remaining time to maintain 30-second intervals
                sleep_time = max(0, 30 - runtime)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                else:
                    logger.warning(f"Signal generation took {runtime:.2f}s - longer than 30s interval")
                
            except Exception as e:
                logger.error(f"Error in scalping loop: {e}")
                time.sleep(30)  # Continue after error
    
    def _generate_signals(self):
        """Generate and process scalping signals."""
        try:
            singapore_tz = pytz.timezone('Asia/Singapore')
            current_time = datetime.now(singapore_tz)
            
            logger.debug(f"🔍 Generating scalping signals at {current_time.strftime('%H:%M:%S')}")
            
            # Generate signals for all symbols with enhanced quality gates
            signals = self.generator.generate_signals(
                symbols=self.symbols,
                min_confidence=self.config.min_signal_confidence  # Use config setting (default 70%)
            )
            
            new_signals = []
            signals_for_trading = []
            
            # **ATOMIC DEDUPLICATION**: Check and register in single operation
            for signal in signals:
                symbol_clean = signal.get('symbol', '').replace('=X', '')
                direction = signal.get('direction', '')
                
                # **CRITICAL**: Use atomic check-and-register to prevent race conditions
                signal_key = self.dedup_manager.generate_signal_key(signal)
                
                # Try to register the signal atomically
                if self.dedup_manager.try_register_signal_atomic(signal, time_window_minutes=15):
                    # Signal was successfully registered (not a duplicate)
                    logger.info(f"✅ NEW SIGNAL: {symbol_clean} {direction} - REGISTERED")
                    
                    # Save to database
                    signal_id = self._save_signal(signal)
                    signal['signal_id'] = signal_id
                    
                    new_signals.append(signal)
                    signals_for_trading.append(signal)
                    
                    # Update local cache for backup
                    cache_key = f"{signal['symbol']}_{signal['direction']}_{signal.get('pattern', 'unknown')}"
                    self.last_signals[cache_key] = {
                        'entry_price': signal['entry_price'],
                        'timestamp': current_time.isoformat()
                    }
                else:
                    # Signal was rejected as duplicate
                    logger.debug(f"🚫 DUPLICATE REJECTED: {symbol_clean} {direction} (atomic check)")
                    # Log more details for debugging
                    entry_price = signal.get('entry_price', 0)
                    pattern = signal.get('pattern', 'unknown')
                    logger.debug(f"   Details: Price={entry_price}, Pattern={pattern}, Key={signal_key[:8]}...")
            
            # Second pass: process ALL new signals for auto-trading (ensures every signal gets processed)
            if signals_for_trading and self.auto_trader:
                logger.info(f"🤖 Processing {len(signals_for_trading)} signals for auto-trading")
                
                try:
                    # Use comprehensive signal processing
                    processing_results = self.auto_trader.process_all_signals(signals_for_trading)
                    
                    # Update signals with trade results
                    for i, signal in enumerate(new_signals):
                        if i < len(processing_results['details']):
                            detail = processing_results['details'][i]
                            if detail.get('trade_success'):
                                signal['trade_id'] = detail.get('trade_id')
                                signal['trade_executed'] = True
                                print(f"🤖 Auto-trade executed: {detail.get('trade_id')}")
                            else:
                                signal['trade_executed'] = False
                                if not detail.get('skipped'):
                                    print(f"⚠️ Auto-trade failed for {signal.get('symbol')}")
                    
                    # Log processing summary
                    logger.info(f"📊 Auto-trading summary: {processing_results['successful_trades']}/{processing_results['total_signals']} successful, {processing_results['skipped_duplicates']} duplicates blocked")
                    
                except Exception as e:
                    logger.error(f"❌ Error in comprehensive signal processing: {e}")
                    # DO NOT use fallback processing to avoid duplicates
                    logger.warning("❌ Skipping fallback processing to prevent duplicate orders")
            
            # Send notifications for new signals
            if new_signals:
                # Log immediate alerts to console
                for signal in new_signals:
                    pattern = signal.get('pattern', 'UNKNOWN')
                    symbol = signal['symbol'].replace('=X', '')
                    direction = signal['direction']
                    entry = signal['entry_price']
                    confidence = signal['confidence'] * 100
                    
                    print(f"\n🚨 IMMEDIATE SCALP SIGNAL 🚨")
                    print(f"⚡ {pattern} detected on {symbol}")
                    print(f"📊 {direction} @ {entry:.5f}" if entry < 10 else f"📊 {direction} @ {entry:.3f}")
                    print(f"✅ Confidence: {confidence:.1f}%")
                    print(f"⏰ {current_time.strftime('%H:%M:%S SGT')}")
                    print(f"🚀 Real-time OANDA data")
                    print("-" * 40)
                
                self._send_notifications(new_signals)
                logger.info(f"📈 Generated {len(new_signals)} new SCALP signals")
            else:
                logger.debug("No new scalping signals generated")
            
            self.stats['signals_generated'] += len(new_signals)
            
            # Periodic cleanup of old duplicate cache entries (every 20 runs = 10 minutes)
            if self.stats['runs'] % 20 == 0:
                self.dedup_manager.cleanup_old_entries(hours=2)
                logger.debug("🧹 Cleaned up old deduplication cache entries")
            
        except Exception as e:
            logger.error(f"Error generating scalping signals: {e}")
    
    def _is_new_signal(self, signal: Dict[str, Any]) -> bool:
        """Check if signal is new (avoid duplicates)."""
        cache_key = f"{signal['symbol']}_{signal['direction']}_{signal.get('pattern', 'unknown')}"
        
        if cache_key not in self.last_signals:
            return True
        
        last_signal = self.last_signals[cache_key]
        
        # Check price difference (consider new if price moved significantly)
        price_diff = abs(signal['entry_price'] - last_signal['entry_price'])
        symbol = signal['symbol']
        
        # Define significant price movement thresholds
        if 'JPY' in symbol:
            threshold = 0.05  # 5 pips for JPY pairs
        else:
            threshold = 0.0005  # 5 pips for other pairs
        
        if price_diff > threshold:
            return True
        
        # Check time difference (consider new if more than 5 minutes old)
        last_time = datetime.fromisoformat(last_signal['timestamp'])
        time_diff = datetime.now(pytz.timezone('Asia/Singapore')) - last_time
        
        return time_diff > timedelta(minutes=5)
    
    def _save_signal(self, signal: Dict[str, Any]) -> str:
        """Save signal to database."""
        try:
            # Map SCALP signal format to database format
            signal_data = {
                'symbol': signal['symbol'],
                'direction': signal['direction'].upper(),  # LONG/SHORT -> BUY/SELL
                'entry_price': float(signal['entry_price']),
                'stop_loss': float(signal.get('stop_loss', signal['entry_price'] * 0.99)),
                'take_profit': float(signal.get('take_profit', signal['entry_price'] * 1.01)),
                'risk_reward': signal.get('risk_reward', 1.0),
                'sl_pips': signal.get('sl_pips', 30.0),  # Increased default from 20.0 to 30.0
                'tp_pips': signal.get('tp_pips', 60.0),  # Increased default from 20.0 to 60.0 for 2:1 RR
                'confidence': float(signal['confidence']),
                'raw_probability': float(signal['confidence']),
                'calibrated_probability': float(signal['confidence']),
                'binary_prediction': 1 if signal['confidence'] > 0.5 else 0,
                'model_version': 'scalp_v1.0',
                'setup_type': signal.get('pattern', 'SCALP'),
                'confluence_score': float(signal.get('confluence_score', signal['confidence'])),
                'setup_strength': 0.8 if signal['confidence'] > 0.7 else 0.6,
                'session': signal.get('session', 'ASIAN'),  
                'market_structure': signal.get('market_structure', 'TRENDING'),
                'entry_reason': signal.get('entry_reason', f"SCALP {signal.get('pattern', 'SETUP')}"),
                'signal_type': 'SCALP',
                'timeframe': signal.get('timeframe', '15m'),
                'pattern': signal.get('pattern', 'SCALP_SETUP'),
                'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                'scheduler_run': True
            }
            
            result = self.db.save_signals([signal_data])
            return result[0] if result else f"duplicate_{int(time.time())}"
            
        except Exception as e:
            logger.error(f"Error saving signal: {e}")
            return f"error_{int(time.time())}"
    
    def _send_notifications(self, signals: List[Dict[str, Any]]):
        """Send Telegram notifications for new signals - all signals in one formatted message."""
        try:
            if not self.notifier.enabled:
                print(f"📱 Telegram disabled - {len(signals)} signals ready for notification")
                print(f"💡 Set up your bot token to get instant alerts!")
                return
            
            # Send all signals in one professionally formatted message
            success = self.notifier.send_scalp_signals_formatted(signals)
            if success:
                self.stats['notifications_sent'] += len(signals)
                print(f"📱 ✅ Telegram alert sent for {len(signals)} signals")
                logger.info(f"📱 Sent formatted notification for {len(signals)} signals")
            else:
                print(f"📱 ❌ Failed to send Telegram alert for {len(signals)} signals")
                logger.warning(f"Failed to send formatted notification for {len(signals)} signals")
                    
        except Exception as e:
            logger.error(f"Error sending notifications: {e}")
            print(f"📱 ❌ Notification error: {e}")
    
    def _update_stats(self, runtime: float):
        """Update performance statistics."""
        self.stats['runs'] += 1
        self.stats['last_run'] = datetime.now(pytz.timezone('Asia/Singapore')).isoformat()
        
        # Update average runtime
        if self.stats['runs'] == 1:
            self.stats['avg_runtime'] = runtime
        else:
            # Exponential moving average
            alpha = 0.1
            self.stats['avg_runtime'] = alpha * runtime + (1 - alpha) * self.stats['avg_runtime']
    
    def _log_performance(self):
        """Log performance statistics."""
        logger.info("📊 Scalping Scheduler Performance:")
        logger.info(f"   Runs: {self.stats['runs']}")
        logger.info(f"   Signals Generated: {self.stats['signals_generated']}")
        logger.info(f"   Notifications Sent: {self.stats['notifications_sent']}")
        logger.info(f"   Avg Runtime: {self.stats['avg_runtime']:.2f}s")
        logger.info(f"   Last Run: {self.stats['last_run']}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status."""
        return {
            'running': self.running,
            'stats': self.stats,
            'symbols': self.symbols,
            'data_source': self.config.data_source,
            'interval': '30 seconds'
        }


def main():
    """Main function to run the scalping scheduler."""
    print("🚀 Starting Real-Time Scalping Signal Scheduler")
    print("=" * 50)
    
    # Check data source
    config = get_settings()
    print(f"Data Source: {config.data_source.upper()}")
    print(f"Symbols: {', '.join(['EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF', 'AUDUSD', 'USDCAD', 'NZDUSD'])}")
    print(f"Interval: Every 30 seconds")
    print(f"Confidence: 60%+")
    print()
    
    # Create and start scheduler
    scheduler = ScalpScheduler()
    
    try:
        scheduler.start()
        
        # Keep main thread alive
        while True:
            time.sleep(60)  # Check every minute
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopping scheduler...")
        scheduler.stop()
        print("✅ Scheduler stopped successfully")


if __name__ == "__main__":
    main()