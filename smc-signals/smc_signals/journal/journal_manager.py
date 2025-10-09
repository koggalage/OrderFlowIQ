"""Journal management for OANDA auto-placed trades."""

import os
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path
import sqlite3
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import select, update

from smc_signals.config import get_settings
from smc_signals.utils.logging import get_logger
from smc_signals.trading.oanda_trading import OandaTradingClient

logger = get_logger(__name__)
settings = get_settings()

# Import auto trading manager for closure notifications
try:
    from smc_signals.trading.auto_trading import AutoTradingManager
    _auto_trading_manager = None
except ImportError:
    logger.warning("Auto trading manager not available - closure notifications will not be sent")
    AutoTradingManager = None
    _auto_trading_manager = None

Base = declarative_base()


class JournalEntry(Base):
    """Journal entry for trade tracking."""
    __tablename__ = 'journal_entries'
    
    id = Column(Integer, primary_key=True)
    trade_id = Column(String(100), unique=True, nullable=False)  # OANDA trade ID
    signal_id = Column(String(100), nullable=False)
    signal_type = Column(String(10), nullable=False)  # 'SCALP', 'DAY', etc.
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # 'BUY', 'SELL'
    timeframe = Column(String(10), nullable=False)
    analysis = Column(Text, nullable=True)
    reason = Column(Text, nullable=True)  # Reason for the signal
    
    # Trade details
    entry_time = Column(DateTime, nullable=False)
    entry_price = Column(Float, nullable=False)
    sl_price = Column(Float, nullable=False)
    tp_price = Column(Float, nullable=False)
    units = Column(Integer, nullable=False)
    
    # Risk management
    risk_pct = Column(Float, nullable=False)
    risk_amount_usd = Column(Float, nullable=False)
    account_balance_before = Column(Float, nullable=False)
    
    # Trade outcome (filled when closed)
    status = Column(String(10), default='OPEN')  # 'OPEN', 'WIN', 'LOSS'
    exit_time = Column(DateTime, nullable=True)
    exit_price = Column(Float, nullable=True)
    realized_pnl_usd = Column(Float, nullable=True)
    realized_r = Column(Float, nullable=True)  # R multiple
    account_balance_after = Column(Float, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class JournalEvent(Base):
    """Journal events for trade history."""
    __tablename__ = 'journal_events'
    
    id = Column(Integer, primary_key=True)
    trade_id = Column(String(100), nullable=False)  # References JournalEntry.trade_id
    event_type = Column(String(20), nullable=False)  # 'OPENED', 'CLOSED', 'MODIFIED'
    event_time = Column(DateTime, nullable=False)
    description = Column(Text, nullable=True)
    data = Column(Text, nullable=True)  # JSON data for additional info
    
    created_at = Column(DateTime, default=datetime.utcnow)


class JournalManager:
    """Manages journal entries for auto-placed trades."""
    
    def __init__(self, config=None):
        """Initialize journal manager."""
        self.config = config or settings
        self.db_path = Path(self.config.db_path).parent / "journal.db"
        self.engine = None
        self.Session = None
        self._init_database()
        
        # Initialize OANDA client for status checks
        try:
            if hasattr(self.config, 'oanda_account_id') and self.config.oanda_account_id:
                self.oanda_client = OandaTradingClient(
                    account_id=self.config.oanda_account_id,
                    api_key=self.config.oanda_api_key,
                    base_url=self.config.oanda_base_url
                )
            else:
                self.oanda_client = None
                logger.warning("OANDA client not initialized - missing configuration")
        except Exception as e:
            logger.error(f"Failed to initialize OANDA client: {e}")
            self.oanda_client = None
    
    def _init_database(self):
        """Initialize the journal database."""
        # Ensure directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create engine and tables
        self.engine = create_engine(f"sqlite:///{self.db_path}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        
        logger.info(f"Journal database initialized: {self.db_path}")
    
    def create_journal_entry(self, signal: Dict[str, Any], trade_result: Dict[str, Any]) -> bool:
        """Create a journal entry for an auto-placed trade."""
        try:
            session = self.Session()
            
            # Extract trade information - ensure trade_id is never None
            trade_id = trade_result.get('trade_id')
            if not trade_id:
                # Generate a fallback trade ID based on signal and timestamp
                signal_id = signal.get('id', signal.get('signal_id', 'unknown'))
                timestamp = int(datetime.now().timestamp())
                trade_id = f"AUTO_{signal_id}_{timestamp}"
                logger.warning(f"No trade_id in result, using fallback: {trade_id}")
            
            # Calculate risk amount in USD
            account_balance = trade_result.get('account_balance_before', 10000.0)  # Default for demo
            risk_pct = trade_result.get('risk_percent', 1.0)
            risk_amount_usd = account_balance * (risk_pct / 100.0)
            
            # Create journal entry
            entry = JournalEntry(
                trade_id=trade_id,
                signal_id=signal.get('id', signal.get('signal_id', 'unknown')),
                signal_type=signal.get('signal_type', 'SCALP'),
                symbol=signal.get('symbol', 'Unknown').replace('=X', ''),
                side=signal.get('direction', 'Unknown').upper(),
                timeframe=signal.get('timeframe', '15m'),
                analysis=signal.get('analysis', signal.get('reasoning', '')),
                reason=signal.get('pattern', signal.get('entry_reason', '')),
                
                entry_time=datetime.now(timezone.utc),
                entry_price=trade_result.get('entry_price', 0.0),
                sl_price=trade_result.get('sl_price', 0.0),
                tp_price=trade_result.get('tp_price', 0.0),
                units=abs(trade_result.get('units', 0)),
                
                risk_pct=risk_pct,
                risk_amount_usd=risk_amount_usd,
                account_balance_before=account_balance,
                
                status='OPEN'
            )
            
            session.add(entry)
            
            # Add initial event
            event = JournalEvent(
                trade_id=trade_id,
                event_type='OPENED',
                event_time=datetime.now(timezone.utc),
                description=f"Trade opened: {entry.side} {entry.units} {entry.symbol}",
                data=json.dumps(trade_result)
            )
            
            session.add(event)
            session.commit()
            
            logger.info(f"✅ Journal entry created for trade {trade_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create journal entry: {e}")
            if 'session' in locals():
                session.rollback()
            return False
        finally:
            if 'session' in locals():
                session.close()
    
    def sync_trade_status(self, trade_id: str) -> bool:
        """Sync trade status with OANDA."""
        if not self.oanda_client:
            logger.warning("Cannot sync trade status - OANDA client not available")
            return False
        
        try:
            session = self.Session()
            
            # Get journal entry
            entry = session.query(JournalEntry).filter_by(trade_id=trade_id).first()
            if not entry or entry.status != 'OPEN':
                return False
            
            # Check trade status in OANDA
            trade_status = self.oanda_client.get_trade_status(trade_id)
            
            if trade_status and trade_status.get('state') == 'CLOSED':
                # Trade is closed, update journal entry
                close_price = float(trade_status.get('price', entry.exit_price or entry.entry_price))
                close_time = datetime.fromisoformat(trade_status.get('closeTime', '').replace('Z', '+00:00'))
                
                # Calculate PnL and R multiple
                pnl = float(trade_status.get('realizedPL', 0.0))
                r_multiple = pnl / entry.risk_amount_usd if entry.risk_amount_usd > 0 else 0.0
                
                # Determine if WIN or LOSS
                if entry.side == 'BUY':
                    is_win = close_price >= entry.tp_price * 0.99  # Allow small slippage
                else:
                    is_win = close_price <= entry.tp_price * 1.01  # Allow small slippage
                
                status = 'WIN' if is_win else 'LOSS'
                
                # Update entry
                entry.status = status
                entry.exit_time = close_time
                entry.exit_price = close_price
                entry.realized_pnl_usd = pnl
                entry.realized_r = r_multiple
                entry.account_balance_after = entry.account_balance_before + pnl
                entry.updated_at = datetime.utcnow()
                
                # Add close event
                event = JournalEvent(
                    trade_id=trade_id,
                    event_type='CLOSED',
                    event_time=close_time,
                    description=f"Trade closed: {status} - PnL: ${pnl:.2f} ({r_multiple:.2f}R)",
                    data=json.dumps(trade_status)
                )
                
                session.add(event)
                session.commit()
                
                # Send trade closure notification
                self._send_closure_notification(entry, status, pnl, r_multiple, close_price, close_time)
                
                logger.info(f"✅ Trade {trade_id} updated: {status} - PnL: ${pnl:.2f}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to sync trade status for {trade_id}: {e}")
            if 'session' in locals():
                session.rollback()
            return False
        finally:
            if 'session' in locals():
                session.close()
    
    def sync_all_open_trades(self) -> int:
        """Sync all open trades with OANDA."""
        if not self.oanda_client:
            logger.warning("Cannot sync trades - OANDA client not available")
            return 0
        
        try:
            session = self.Session()
            
            # Get all open trades
            open_trades = session.query(JournalEntry).filter_by(status='OPEN').all()
            
            synced_count = 0
            for trade in open_trades:
                if self.sync_trade_status(trade.trade_id):
                    synced_count += 1
            
            logger.info(f"✅ Synced {synced_count}/{len(open_trades)} open trades")
            return synced_count
            
        except Exception as e:
            logger.error(f"Failed to sync open trades: {e}")
            return 0
        finally:
            if 'session' in locals():
                session.close()
    
    def get_journal_entries(self, date: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get journal entries for a specific date or recent entries."""
        try:
            session = self.Session()
            
            query = session.query(JournalEntry)
            
            if date:
                # Filter by date
                target_date = datetime.strptime(date, '%Y-%m-%d').date()
                query = query.filter(JournalEntry.entry_time >= target_date)
                query = query.filter(JournalEntry.entry_time < target_date + timedelta(days=1))
            
            # Order by most recent first
            entries = query.order_by(JournalEntry.entry_time.desc()).limit(limit).all()
            
            # Convert to dict format
            result = []
            for entry in entries:
                result.append({
                    'id': entry.id,
                    'trade_id': entry.trade_id,
                    'signal_id': entry.signal_id,
                    'signal_type': entry.signal_type,
                    'symbol': entry.symbol,
                    'side': entry.side,
                    'timeframe': entry.timeframe,
                    'analysis': entry.analysis,
                    'reason': entry.reason,
                    'entry_time': entry.entry_time,
                    'entry_price': entry.entry_price,
                    'sl_price': entry.sl_price,
                    'tp_price': entry.tp_price,
                    'units': entry.units,
                    'risk_pct': entry.risk_pct,
                    'risk_amount_usd': entry.risk_amount_usd,
                    'account_balance_before': entry.account_balance_before,
                    'status': entry.status,
                    'exit_time': entry.exit_time,
                    'exit_price': entry.exit_price,
                    'realized_pnl_usd': entry.realized_pnl_usd,
                    'realized_r': entry.realized_r,
                    'account_balance_after': entry.account_balance_after,
                    'created_at': entry.created_at,
                    'updated_at': entry.updated_at
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get journal entries: {e}")
            return []
        finally:
            if 'session' in locals():
                session.close()
    
    def get_journal_summary(self, date: Optional[str] = None) -> Dict[str, Any]:
        """Get journal summary statistics."""
        try:
            session = self.Session()
            
            query = session.query(JournalEntry)
            
            if date:
                target_date = datetime.strptime(date, '%Y-%m-%d').date()
                query = query.filter(JournalEntry.entry_time >= target_date)
                query = query.filter(JournalEntry.entry_time < target_date + timedelta(days=1))
            
            entries = query.all()
            
            total_trades = len(entries)
            open_trades = len([e for e in entries if e.status == 'OPEN'])
            wins = len([e for e in entries if e.status == 'WIN'])
            losses = len([e for e in entries if e.status == 'LOSS'])
            
            total_pnl = sum([e.realized_pnl_usd or 0.0 for e in entries if e.realized_pnl_usd])
            total_r = sum([e.realized_r or 0.0 for e in entries if e.realized_r])
            
            win_rate = (wins / (wins + losses)) * 100 if (wins + losses) > 0 else 0.0
            avg_r = total_r / (wins + losses) if (wins + losses) > 0 else 0.0
            
            return {
                'total_trades': total_trades,
                'open_trades': open_trades,
                'wins': wins,
                'losses': losses,
                'win_rate': win_rate,
                'total_pnl_usd': total_pnl,
                'total_r': total_r,
                'avg_r': avg_r
            }
            
        except Exception as e:
            logger.error(f"Failed to get journal summary: {e}")
            return {}
        finally:
            if 'session' in locals():
                session.close()
    
    def get_available_dates(self) -> List[str]:
        """Get list of available dates with journal entries."""
        try:
            session = self.Session()
            
            # Get distinct dates
            dates = session.query(JournalEntry.entry_time).distinct().all()
            
            # Format as date strings
            date_strings = [date[0].strftime('%Y-%m-%d') for date in dates if date[0]]
            return sorted(set(date_strings), reverse=True)
            
        except Exception as e:
            logger.error(f"Failed to get available dates: {e}")
            return []
        finally:
            if 'session' in locals():
                session.close()
    
    def _send_closure_notification(self, entry, status: str, pnl: float, r_multiple: float, close_price: float, close_time):
        """Send trade closure notification via auto trading manager."""
        global _auto_trading_manager
        
        try:
            # Initialize auto trading manager if not already done
            if _auto_trading_manager is None and AutoTradingManager is not None:
                _auto_trading_manager = AutoTradingManager()
            
            # Send notification if manager is available
            if _auto_trading_manager is not None:
                _auto_trading_manager.send_trade_closure_notification(
                    entry, status, pnl, r_multiple, close_price, close_time
                )
            else:
                logger.debug("Auto trading manager not available - skipping closure notification")
                
        except Exception as e:
            logger.error(f"Failed to send closure notification: {e}")


# Global journal manager instance
journal_manager = None

def get_journal_manager():
    """Get global journal manager instance."""
    global journal_manager
    if journal_manager is None:
        journal_manager = JournalManager()
    return journal_manager