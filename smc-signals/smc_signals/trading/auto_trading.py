"""Auto-trading manager for executing scalp signals automatically."""

import os
import json
from datetime import datetime
from typing import Dict, Any, Optional
from smc_signals.trading.oanda_trading import OandaTradingClient
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.utils.logging import setup_logger
from smc_signals.utils.deduplication import get_deduplication_manager

logger = setup_logger(__name__)

# Import journal manager for trade tracking
try:
    from smc_signals.journal.journal_manager import get_journal_manager
except ImportError:
    logger.warning("Journal manager not available - journal entries will not be created")
    get_journal_manager = None


class AutoTradingManager:
    """Manages automatic execution of scalp trading signals."""
    
    def __init__(self, config=None):
        """Initialize auto-trading manager."""
        self.config = config
        self.enabled = self._get_auto_trading_enabled()
        self.dedup_manager = get_deduplication_manager()
        
        # Initialize trading client
        try:
            if self.enabled and config:
                self.trading_client = OandaTradingClient(
                    account_id=config.oanda_account_id,
                    api_key=config.oanda_api_key,
                    base_url=config.oanda_base_url
                )
            else:
                self.trading_client = None
        except Exception as e:
            logger.error(f"Failed to initialize OANDA trading client: {e}")
            self.trading_client = None
            self.enabled = False
        
        # Initialize Telegram notifier for trading confirmations
        self.notifier = self._init_trading_notifier()
        
        # Trade tracking
        self.executed_trades = {}
        self.trade_log_file = "trade_log.json"
        
        if self.enabled:
            logger.info("✅ Auto-trading ENABLED for SCALP signals")
        else:
            logger.info("⚪ Auto-trading DISABLED")
    
    def _get_auto_trading_enabled(self) -> bool:
        """Check if auto-trading is enabled from environment variables."""
        # Check multiple possible environment variable names
        enabled_vars = [
            os.environ.get('SMC_AUTO_TRADING_ENABLED', '').lower(),
            os.environ.get('AUTO_TRADING_ENABLED', '').lower(),
            os.environ.get('SCALP_AUTO_TRADING', '').lower()
        ]
        
        for var in enabled_vars:
            if var in ['true', '1', 'yes', 'on', 'enabled']:
                return True
        
        # Default to enabled if not explicitly disabled
        return True
    
    def _init_trading_notifier(self) -> Optional[TelegramNotifier]:
        """Initialize Telegram notifier for trading confirmations."""
        try:
            # Use specific trading bot credentials from config
            trading_bot_token = ''
            trading_chat_id = ''
            
            if self.config:
                # Get trading bot credentials from config (loaded from .env)
                trading_bot_token = getattr(self.config, 'trading_bot_token', '')
                trading_chat_id = getattr(self.config, 'trading_chat_id', '')
            
            # Fallback to environment variables if not in config
            if not trading_bot_token:
                trading_bot_token = os.environ.get('SMC_TRADING_BOT_TOKEN', '')
            if not trading_chat_id:
                trading_chat_id = os.environ.get('SMC_TRADING_CHAT_ID', '')
            
            if trading_bot_token and trading_chat_id:
                # Create a custom config for trading notifications
                class TradingConfig:
                    def __init__(self):
                        self.telegram_enabled = True
                        self.telegram_bot_token = trading_bot_token
                        self.telegram_recipients = [trading_chat_id]
                        self.telegram_timeout = 10
                
                config = TradingConfig()
                logger.info(f"✅ Trading notifier configured with bot: {trading_bot_token[:20]}... chat: {trading_chat_id}")
                return TelegramNotifier(config, signal_type="TRADING")
            else:
                logger.warning("Trading bot credentials not found in config or environment")
                return TelegramNotifier(self.config, signal_type="SCALP") if self.config else None
                
        except Exception as e:
            logger.error(f"Failed to initialize trading notifier: {e}")
            return None
    
    def should_execute_signal(self, signal: Dict[str, Any]) -> bool:
        """Check if signal should be auto-executed with enhanced duplicate prevention."""
        if not self.enabled:
            logger.debug("Auto-trading disabled")
            return False
        
        if not self.trading_client:
            logger.warning("Trading client not available")
            return False
        
        # Only execute SCALP signals
        signal_type = signal.get('signal_type', signal.get('type', '')).upper()
        if signal_type != 'SCALP':
            logger.debug(f"Skipping non-SCALP signal: {signal_type}")
            return False
        
        # Enhanced signal validation with defaults
        symbol = signal.get('symbol', '')
        direction = signal.get('direction', '')
        entry_price = signal.get('entry_price', 0)
        
        if not symbol:
            logger.error(f"Signal missing symbol: {signal}")
            return False
            
        if direction not in ['LONG', 'SHORT', 'BUY', 'SELL']:
            logger.error(f"Invalid direction '{direction}' for signal: {signal}")
            return False
            
        if not entry_price or entry_price <= 0:
            logger.error(f"Invalid entry price '{entry_price}' for signal: {signal}")
            return False
        
        # Enhanced duplicate prevention: Check signal fingerprint
        signal_fingerprint = f"{symbol}_{direction}_{entry_price:.5f}"
        
        if hasattr(self, '_processed_signals_cache'):
            current_time = datetime.now()
            # Clean old entries
            self._processed_signals_cache = {
                k: v for k, v in self._processed_signals_cache.items() 
                if (current_time - v['timestamp']).total_seconds() < 300
            }
            
            if signal_fingerprint in self._processed_signals_cache:
                time_since = (current_time - self._processed_signals_cache[signal_fingerprint]['timestamp']).total_seconds()
                if time_since < 180:  # Within 3 minutes
                    logger.warning(f"🚫 SIGNAL DUPLICATE BLOCKED: {symbol} {direction} @ {entry_price} (processed {time_since:.0f}s ago)")
                    return False
        
        # Check if signal already executed (allow retry if failed)
        signal_id = signal.get('id', signal.get('signal_id', ''))
        if signal_id in self.executed_trades:
            trade_result = self.executed_trades[signal_id]
            if trade_result.get('success', False):
                logger.debug(f"Signal {signal_id} already executed successfully")
                return False
            else:
                logger.info(f"Retrying failed signal {signal_id}")
        
        logger.info(f"✅ Signal validation passed: {symbol} {direction} @ {entry_price}")
        return True
    
    def execute_signal(self, signal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Execute a trading signal automatically with enhanced duplicate prevention."""
        
        if not self.should_execute_signal(signal):
            return {'success': False, 'skipped': True, 'error': 'signal_validation_failed'}
        
        signal_id = signal.get('id', signal.get('signal_id', f"signal_{int(datetime.now().timestamp())}"))
        
        # Mark this signal as being processed (in case validation didn't catch it)
        symbol = signal.get('symbol', '')
        direction = signal.get('direction', '')
        entry_price = signal.get('entry_price', 0)
        signal_fingerprint = f"{symbol}_{direction}_{entry_price:.5f}"
        
        if not hasattr(self, '_processed_signals_cache'):
            self._processed_signals_cache = {}
            
        self._processed_signals_cache[signal_fingerprint] = {
            'timestamp': datetime.now(),
            'signal_id': signal_id
        }
        
        # Always create a journal entry for the signal attempt
        journal_entry_created = False
        
        try:
            logger.info(f"🚀 Executing SCALP signal: {symbol} {direction}")
            
            # Place market order with retry mechanism
            trade_result = self._place_order_with_retry(signal, max_retries=2)
            
            if trade_result and trade_result.get('success'):
                # Signal was already registered by scheduler - no need to register again
                
                # Log successful trade
                self.executed_trades[signal_id] = trade_result
                self._log_trade(signal, trade_result)
                
                # Create journal entry for successful trade
                journal_entry_created = self._create_journal_entry(signal, trade_result)
                
                # Send Telegram confirmation
                self._send_trade_confirmation(signal, trade_result)
                
                logger.info(f"✅ Trade executed successfully: {trade_result.get('trade_id')}")
                return trade_result
            else:
                # Order failed - create failed journal entry
                error_msg = trade_result.get('error', 'Unknown error') if trade_result else 'Failed to place order'
                logger.error(f"❌ Failed to execute signal {signal_id}: {error_msg}")
                
                # Create journal entry for failed attempt
                if not journal_entry_created:
                    failed_trade_result = {
                        'success': False,
                        'error': error_msg,
                        'signal_id': signal_id,
                        'trade_id': f"FAILED_{signal_id}",
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    self._create_journal_entry(signal, failed_trade_result, status='FAILED')
                
                # Send failure notification
                self._send_trade_failure(signal, error_msg)
                
                # Store failed attempt
                self.executed_trades[signal_id] = {'success': False, 'error': error_msg}
                return None
                
        except Exception as e:
            logger.error(f"❌ Error executing signal {signal_id}: {e}")
            
            # Create journal entry for error
            if not journal_entry_created:
                error_trade_result = {
                    'success': False,
                    'error': str(e),
                    'signal_id': signal_id,
                    'trade_id': f"ERROR_{signal_id}",
                    'timestamp': datetime.utcnow().isoformat()
                }
                self._create_journal_entry(signal, error_trade_result, status='ERROR')
            
            self._send_trade_failure(signal, str(e))
            
            # Store error attempt
            self.executed_trades[signal_id] = {'success': False, 'error': str(e)}
            return None
    
    def _log_trade(self, signal: Dict[str, Any], trade_result: Dict[str, Any]):
        """Log trade details to file."""
        try:
            trade_log = {
                'timestamp': datetime.utcnow().isoformat(),
                'signal': {
                    'id': signal.get('id'),
                    'symbol': signal.get('symbol'),
                    'direction': signal.get('direction'),
                    'pattern': signal.get('pattern'),
                    'confidence': signal.get('confidence')
                },
                'trade': trade_result
            }
            
            # Append to log file
            log_entries = []
            if os.path.exists(self.trade_log_file):
                try:
                    with open(self.trade_log_file, 'r') as f:
                        log_entries = json.load(f)
                except:
                    log_entries = []
            
            log_entries.append(trade_log)
            
            # Keep last 100 trades
            if len(log_entries) > 100:
                log_entries = log_entries[-100:]
            
            with open(self.trade_log_file, 'w') as f:
                json.dump(log_entries, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to log trade: {e}")
    
    def _place_order_with_retry(self, signal: Dict[str, Any], max_retries: int = 2) -> Optional[Dict[str, Any]]:
        """Place order with retry mechanism."""
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    logger.info(f"🔄 Retry attempt {attempt} for {signal.get('symbol')}")
                
                trade_result = self.trading_client.place_market_order(signal)
                
                if trade_result and trade_result.get('success'):
                    return trade_result
                elif attempt < max_retries:
                    # Wait briefly before retry
                    import time
                    time.sleep(1)
                    continue
                else:
                    return trade_result
                    
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(f"⚠️ Order attempt {attempt + 1} failed: {e}, retrying...")
                    import time
                    time.sleep(1)
                    continue
                else:
                    logger.error(f"❌ All order attempts failed: {e}")
                    return {'success': False, 'error': str(e)}
        
        return None
    
    def _create_journal_entry(self, signal: Dict[str, Any], trade_result: Dict[str, Any], status: str = 'AUTO') -> bool:
        """Create journal entry for trade tracking - ALWAYS creates entry."""
        if not get_journal_manager:
            logger.debug("Journal manager not available - skipping journal entry")
            return False
        
        try:
            journal_manager = get_journal_manager()
            
            # Ensure we have all required fields for journal entry
            enhanced_signal = signal.copy()
            enhanced_trade_result = trade_result.copy()
            
            # Add status information
            if not trade_result.get('success', False):
                enhanced_trade_result['status'] = status
                enhanced_trade_result['notes'] = f"Auto-trading {status.lower()}: {trade_result.get('error', 'Unknown error')}"
            
            success = journal_manager.create_journal_entry(enhanced_signal, enhanced_trade_result)
            
            if success:
                trade_id = enhanced_trade_result.get('trade_id', 'N/A')
                logger.info(f"📝 Journal entry created for {status} trade {trade_id}")
                return True
            else:
                logger.error(f"❌ Failed to create journal entry for {status} trade")
                return False
                
        except Exception as e:
            logger.error(f"❌ Exception creating journal entry: {e}")
            return False
    
    def _send_trade_confirmation(self, signal: Dict[str, Any], trade_result: Dict[str, Any]):
        """Send Telegram confirmation of successful trade."""
        if not self.notifier:
            return
        
        try:
            # Format confirmation message
            symbol = trade_result.get('instrument', signal.get('symbol', 'Unknown')).replace('_', '')
            direction = trade_result.get('direction', 'Unknown')
            units = abs(trade_result.get('units', 0))
            entry_price = trade_result.get('entry_price', 0)
            sl_price = trade_result.get('sl_price', 0)
            tp_price = trade_result.get('tp_price', 0)
            risk_percent = trade_result.get('risk_percent', 1.0)
            trade_id = trade_result.get('trade_id', 'Unknown')
            
            # Get current Singapore time
            sg_time = datetime.now().strftime('%H:%M:%S SGT')
            
            message = f"""🤖 <b>[SCALP] Order Placed</b> 🤖

📊 <b>Instrument:</b> {symbol}
📈 <b>Side:</b> {direction}
💰 <b>Units:</b> {units:,}

🎯 <b>Entry Price:</b> {entry_price:.5f}
🛑 <b>Stop Loss:</b> {sl_price:.5f}
🎪 <b>Take Profit:</b> {tp_price:.5f}
⚠️ <b>Risk:</b> {risk_percent:.1f}% of balance

🆔 <b>Trade ID:</b> {trade_id}
⏰ <b>Executed:</b> {sg_time}

<b>🚀 Auto-Trading Active</b> | <b>🟢 DEMO</b>"""
            
            # Send message
            success = self.notifier._send_message(message)
            if success:
                logger.info("✅ Trade confirmation sent to Telegram")
            else:
                logger.warning("❌ Failed to send trade confirmation")
                
        except Exception as e:
            logger.error(f"Error sending trade confirmation: {e}")
    
    def _send_trade_failure(self, signal: Dict[str, Any], error_msg: str):
        """Send Telegram notification of trade failure."""
        if not self.notifier:
            return
        
        try:
            symbol = signal.get('symbol', 'Unknown').replace('=X', '')
            direction = signal.get('direction', 'Unknown')
            sg_time = datetime.now().strftime('%H:%M:%S SGT')
            
            message = f"""⚠️ <b>[SCALP] Order Failed</b> ⚠️

📊 <b>Instrument:</b> {symbol}
📈 <b>Side:</b> {direction}
❌ <b>Error:</b> {error_msg[:100]}{'...' if len(error_msg) > 100 else ''}
⏰ <b>Time:</b> {sg_time}

<b>🔍 Check logs for details</b>"""
            
            success = self.notifier._send_message(message)
            if success:
                logger.info("✅ Trade failure notification sent")
                
        except Exception as e:
            logger.error(f"Error sending trade failure notification: {e}")
    
    def send_trade_closure_notification(self, journal_entry, status: str, pnl: float, r_multiple: float, close_price: float, close_time):
        """Send Telegram notification when a trade is closed."""
        if not self.notifier:
            return
        
        try:
            # Extract trade details
            symbol = journal_entry.symbol.replace('_', '').replace('=X', '')
            direction = journal_entry.side
            entry_price = journal_entry.entry_price
            exit_price = close_price
            trade_id = journal_entry.trade_id
            units = abs(journal_entry.position_size)
            
            # Format closure time
            sg_time = close_time.strftime('%H:%M:%S SGT') if hasattr(close_time, 'strftime') else str(close_time)
            
            # Determine emoji based on win/loss
            status_emoji = "🟢" if status == "WIN" else "🔴"
            result_emoji = "🎉" if status == "WIN" else "😔"
            
            # Calculate percentage return
            price_diff = abs(exit_price - entry_price)
            pct_return = (price_diff / entry_price) * 100 if entry_price > 0 else 0
            
            message = f"""{status_emoji} <b>[SCALP] Order Closed</b> {result_emoji}

📊 <b>Instrument:</b> {symbol}
📈 <b>Side:</b> {direction}
💰 <b>Units:</b> {units:,}

🎯 <b>Entry:</b> {entry_price:.5f}
🏁 <b>Exit:</b> {exit_price:.5f}
📈 <b>Price Move:</b> {pct_return:.2f}%

💵 <b>P&L:</b> ${pnl:+.2f}
⚡ <b>R Multiple:</b> {r_multiple:+.2f}R
🎯 <b>Result:</b> <b>{status}</b>

🆔 <b>Trade ID:</b> {trade_id}
⏰ <b>Closed:</b> {sg_time}

<b>🚀 Auto-Trading Active</b> | <b>🟢 DEMO</b>"""
            
            # Send message
            success = self.notifier._send_message(message)
            if success:
                logger.info(f"✅ Trade closure notification sent: {symbol} {status}")
            else:
                logger.warning("❌ Failed to send trade closure notification")
                
        except Exception as e:
            logger.error(f"Error sending trade closure notification: {e}")
    
    def get_trade_summary(self) -> Dict[str, Any]:
        """Get summary of executed trades."""
        return {
            'enabled': self.enabled,
            'total_trades': len(self.executed_trades),
            'last_trade': max([t.get('timestamp', '') for t in self.executed_trades.values()]) if self.executed_trades else None,
            'trades': list(self.executed_trades.values())
        }
    
    def get_account_status(self) -> Optional[Dict[str, Any]]:
        """Get current account status."""
        if not self.trading_client:
            return None
        
        return self.trading_client.get_account_details()
    
    def disable_auto_trading(self):
        """Disable auto-trading."""
        self.enabled = False
        logger.info("⚪ Auto-trading DISABLED")
    
    def enable_auto_trading(self):
        """Enable auto-trading."""
        if self.trading_client:
            self.enabled = True
            logger.info("✅ Auto-trading ENABLED")
        else:
            logger.error("❌ Cannot enable auto-trading: trading client not available")
    
    def process_all_signals(self, signals: list) -> Dict[str, Any]:
        """Process all signals and ensure each gets proper handling."""
        results = {
            'total_signals': len(signals),
            'processed': 0,
            'successful_trades': 0,
            'failed_trades': 0,
            'skipped_duplicates': 0,
            'journal_entries': 0,
            'notifications_sent': 0,
            'details': []
        }
        
        logger.info(f"🔄 Processing {len(signals)} signals for auto-trading")
        
        for i, signal in enumerate(signals, 1):
            signal_symbol = signal.get('symbol', 'UNKNOWN')
            signal_direction = signal.get('direction', 'UNKNOWN')
            
            logger.info(f"📊 Processing signal {i}/{len(signals)}: {signal_symbol} {signal_direction}")
            
            try:
                # Attempt to execute the signal
                trade_result = self.execute_signal(signal)
                
                result_detail = {
                    'signal_id': signal.get('id', signal.get('signal_id')),
                    'symbol': signal_symbol,
                    'direction': signal_direction,
                    'processed': True
                }
                
                if trade_result and trade_result.get('skipped'):
                    # Signal was skipped due to duplicate detection
                    results['skipped_duplicates'] += 1
                    result_detail['processed'] = False
                    result_detail['skipped'] = True
                    result_detail['skip_reason'] = trade_result.get('error', 'duplicate')
                    logger.info(f"🚫 Signal {i} skipped ({trade_result.get('error', 'duplicate')})")
                elif trade_result and trade_result.get('success'):
                    results['successful_trades'] += 1
                    results['processed'] += 1
                    result_detail['trade_success'] = True
                    result_detail['trade_id'] = trade_result.get('trade_id')
                    logger.info(f"✅ Signal {i} executed successfully: {trade_result.get('trade_id')}")
                elif trade_result:
                    results['failed_trades'] += 1
                    results['processed'] += 1
                    result_detail['trade_success'] = False
                    result_detail['error'] = trade_result.get('error')
                    logger.warning(f"⚠️ Signal {i} execution failed: {trade_result.get('error')}")
                else:
                    results['failed_trades'] += 1
                    results['processed'] += 1
                    result_detail['trade_success'] = False
                    logger.warning(f"⚠️ Signal {i} execution failed")
                
                results['details'].append(result_detail)
                
            except Exception as e:
                logger.error(f"❌ Error processing signal {i}: {e}")
                results['details'].append({
                    'signal_id': signal.get('id', signal.get('signal_id')),
                    'symbol': signal_symbol,
                    'direction': signal_direction,
                    'processed': False,
                    'error': str(e)
                })
        
        # Log summary
        logger.info(f"📈 Signal processing complete:")
        logger.info(f"   Total: {results['total_signals']}")
        logger.info(f"   Processed: {results['processed']}")
        logger.info(f"   Successful: {results['successful_trades']}")
        logger.info(f"   Failed: {results['failed_trades']}")
        logger.info(f"   Skipped (duplicates): {results['skipped_duplicates']}")
        
        return results