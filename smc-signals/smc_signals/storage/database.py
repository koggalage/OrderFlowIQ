"""Model storage and database operations."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import json
import sqlite3

import pandas as pd
import pytz
from sqlalchemy import (
    Boolean, Column, DateTime, Float, Integer, String, Text, 
    create_engine, MetaData, Table
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.sql import select, insert, update, delete

from smc_signals.config import get_settings
from smc_signals.utils.logging import get_logger

# Get settings instance
settings = get_settings()

# Import notifications after logger to avoid circular imports
try:
    from smc_signals.notifications import send_signal_notification
except ImportError:
    # Graceful fallback if notifications not available
    def send_signal_notification(signal):
        return False

logger = get_logger(__name__)


class DatabaseManager:
    """Manages SQLite database operations."""
    
    def __init__(self, db_path: Optional[Union[str, Path]] = None):
        # Convert to Path object if string provided
        if db_path is None:
            self.db_path = settings.get_db_path()
        elif isinstance(db_path, str):
            self.db_path = Path(db_path)
        else:
            self.db_path = db_path
            
        self.engine: Optional[Engine] = None
        self.metadata = MetaData()
        
        # Define tables
        self._define_tables()
    
    def _define_tables(self):
        """Define database tables."""
        # Model runs table
        self.model_runs = Table(
            'model_runs',
            self.metadata,
            Column('id', Integer, primary_key=True),
            Column('version', String(50), unique=True, nullable=False),
            Column('created_at', DateTime, nullable=False),
            Column('config', JSON, nullable=False),
            Column('metrics', JSON, nullable=False),
            Column('feature_importance', JSON, nullable=True),
            Column('model_path', String(500), nullable=False),
            Column('is_active', Boolean, default=False),
            Column('notes', Text, nullable=True)
        )
        
        # Signals table
        self.signals = Table(
            'signals',
            self.metadata,
            Column('id', Integer, primary_key=True),
            Column('signal_id', String(100), unique=True, nullable=False),
            Column('symbol', String(20), nullable=False),
            Column('direction', String(10), nullable=False),
            Column('entry_price', Float, nullable=False),
            Column('stop_loss', Float, nullable=False),
            Column('take_profit', Float, nullable=False),
            Column('risk_reward', Float, nullable=False),
            Column('sl_pips', Float, nullable=False),
            Column('tp_pips', Float, nullable=False),
            Column('breakeven_win_rate', Float, nullable=False),
            Column('risk_percentage', Float, nullable=False),
            Column('reward_percentage', Float, nullable=False),
            Column('entry_reason', String(200), nullable=False),
            Column('sl_reason', String(200), nullable=False),
            Column('tp_reason', String(200), nullable=False),
            Column('confidence', Float, nullable=False),
            Column('raw_probability', Float, nullable=False),
            Column('calibrated_probability', Float, nullable=False),
            Column('binary_prediction', Integer, nullable=False),
            Column('model_version', String(50), nullable=False),
            Column('setup_type', String(50), nullable=False),
            Column('confluence_score', Float, nullable=False),
            Column('setup_strength', Float, nullable=False),
            Column('session', String(20), nullable=False),
            Column('market_structure', String(20), nullable=False),
            Column('quality_score', Float, nullable=False),
            Column('rank', Integer, nullable=False),
            Column('reasoning', Text, nullable=True),
            Column('setup_data', JSON, nullable=False),
            Column('features', JSON, nullable=False),
            Column('created_at', DateTime, nullable=False),
            Column('is_active', Boolean, default=True),
            Column('outcome', String(20), nullable=True),  # WIN/LOSS/PENDING
            Column('outcome_pips', Float, nullable=True),
            Column('outcome_updated_at', DateTime, nullable=True),
            Column('notified_at', DateTime, nullable=True),  # Telegram notification timestamp
            # SCALP-specific fields
            Column('signal_type', String(10), default='swing'),  # 'swing', 'scalp', or 'day'
            Column('timeframe', String(10), default='15m'),  # '1m', '5m', '15m', etc.
            Column('pattern', String(50), nullable=True),  # Pattern/setup name for SCALP
            Column('valid_until', DateTime, nullable=True),  # Expiry time for SCALP signals
            Column('setup_index', Integer, nullable=True)  # Setup index from original system
        )
        
        # Signal performance tracking
        self.signal_performance = Table(
            'signal_performance',
            self.metadata,
            Column('id', Integer, primary_key=True),
            Column('signal_id', String(100), nullable=False),
            Column('timestamp', DateTime, nullable=False),
            Column('current_price', Float, nullable=False),
            Column('unrealized_pips', Float, nullable=False),
            Column('drawdown_pips', Float, nullable=False),
            Column('time_in_trade_hours', Float, nullable=False)
        )
    
    def connect(self) -> Engine:
        """Connect to database and create tables if needed."""
        if self.engine is None:
            # Ensure directory exists
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create engine
            self.engine = create_engine(f"sqlite:///{self.db_path}")
            
            # Create tables
            self.metadata.create_all(self.engine)
            
            logger.info(f"Connected to database: {self.db_path}")
        
        return self.engine
    
    def close(self):
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
            self.engine = None
    
    def save_model_run(
        self,
        version: str,
        config: Dict,
        metrics: Dict,
        model_path: str,
        feature_importance: Optional[Dict] = None,
        notes: Optional[str] = None,
        set_active: bool = True
    ) -> int:
        """Save model run information.
        
        Args:
            version: Model version
            config: Training configuration
            metrics: Model metrics
            model_path: Path to saved model
            feature_importance: Feature importance scores
            notes: Optional notes
            set_active: Whether to set as active model
            
        Returns:
            Model run ID
        """
        engine = self.connect()
        
        with engine.begin() as conn:
            # Deactivate other models if setting as active
            if set_active:
                conn.execute(
                    update(self.model_runs).values(is_active=False)
                )
            
            # Insert new model run
            result = conn.execute(
                insert(self.model_runs).values(
                    version=version,
                    created_at=datetime.now(),
                    config=config,
                    metrics=metrics,
                    feature_importance=feature_importance,
                    model_path=model_path,
                    is_active=set_active,
                    notes=notes
                )
            )
            
            run_id = result.inserted_primary_key[0]
            
            logger.info(f"Saved model run {version} with ID {run_id}")
            return run_id
    
    def get_model_run(self, version: str) -> Optional[Dict]:
        """Get model run by version.
        
        Args:
            version: Model version
            
        Returns:
            Model run data or None
        """
        engine = self.connect()
        
        with engine.connect() as conn:
            result = conn.execute(
                select(self.model_runs).where(self.model_runs.c.version == version)
            ).fetchone()
            
            if result:
                return dict(result._mapping)
            else:
                return None
    
    def get_latest_model_run(self) -> Optional[Dict]:
        """Get latest active model run.
        
        Returns:
            Latest model run data or None
        """
        engine = self.connect()
        
        with engine.connect() as conn:
            result = conn.execute(
                select(self.model_runs)
                .where(self.model_runs.c.is_active == True)
                .order_by(self.model_runs.c.created_at.desc())
                .limit(1)
            ).fetchone()
            
            if result:
                return dict(result._mapping)
            else:
                return None
    
    def list_model_runs(self, limit: int = 10) -> List[Dict]:
        """List recent model runs.
        
        Args:
            limit: Maximum number of runs to return
            
        Returns:
            List of model run data
        """
        engine = self.connect()
        
        with engine.connect() as conn:
            results = conn.execute(
                select(self.model_runs)
                .order_by(self.model_runs.c.created_at.desc())
                .limit(limit)
            ).fetchall()
            
            return [dict(row._mapping) for row in results]
    
    def save_signals(self, signals: List[Dict]) -> List[int]:
        """Save signals to database.
        
        Args:
            signals: List of signal dictionaries
            
        Returns:
            List of signal IDs
        """
        if not signals:
            return []
        
        engine = self.connect()
        signal_ids = []
        
        with engine.begin() as conn:
            for signal in signals:
                # Create unique signal ID
                signal_id = self._create_signal_id(signal)
                
                try:
                    result = conn.execute(
                        insert(self.signals).values(
                            signal_id=signal_id,
                            symbol=signal["symbol"],
                            direction=signal["direction"],
                            entry_price=signal["entry_price"],
                            stop_loss=signal["stop_loss"],
                            take_profit=signal["take_profit"],
                            risk_reward=signal["risk_reward"],
                            sl_pips=signal.get("sl_pips", 0.0),
                            tp_pips=signal.get("tp_pips", 0.0),
                            breakeven_win_rate=signal.get("breakeven_win_rate", 0.5),
                            risk_percentage=signal.get("risk_percentage", 0.0),
                            reward_percentage=signal.get("reward_percentage", 0.0),
                            entry_reason=signal.get("entry_reason", ""),
                            sl_reason=signal.get("sl_reason", ""),
                            tp_reason=signal.get("tp_reason", ""),
                            confidence=signal["confidence"],
                            raw_probability=signal["raw_probability"],
                            calibrated_probability=signal["calibrated_probability"],
                            binary_prediction=signal["binary_prediction"],
                            model_version=signal["model_version"],
                            setup_type=signal["setup_type"],
                            confluence_score=signal["confluence_score"],
                            setup_strength=signal["setup_strength"],
                            session=signal["session"],
                            market_structure=signal["market_structure"],
                            quality_score=signal.get("quality_score", 0.0),
                            rank=signal.get("rank", 0),
                            reasoning=signal.get("reasoning"),
                            setup_data=self._extract_setup_data(signal),
                            features=signal.get("features", {}),
                            created_at=datetime.now(),
                            # New SCALP columns
                            signal_type=signal.get("signal_type", "swing"),
                            timeframe=signal.get("timeframe", "15m"),
                            pattern=signal.get("pattern", signal.get("setup_type", "")),
                            valid_until=signal.get("valid_until"),
                            setup_index=signal.get("setup_index", 0)
                        )
                    )
                    
                    signal_ids.append(result.inserted_primary_key[0])
                    
                except IntegrityError:
                    # Signal already exists, skip
                    logger.debug(f"Signal {signal_id} already exists")
                    continue
        
        logger.info(f"Saved {len(signal_ids)} new signals")
        
        # Disable database notifications - use scheduler notifications only
        # This prevents duplicate messages
        # if signal_ids:
        #     self._send_notifications_for_new_signals(signals, signal_ids)
        
        return signal_ids
    
    def get_signals(
        self,
        symbol: Optional[str] = None,
        days_back: int = 7,
        min_confidence: Optional[float] = None,
        active_only: bool = True
    ) -> List[Dict]:
        """Get signals from database.
        
        Args:
            symbol: Filter by symbol
            days_back: Number of days to look back
            min_confidence: Minimum confidence threshold
            active_only: Only return active signals
            
        Returns:
            List of signal data
        """
        engine = self.connect()
        
        query = select(self.signals)
        
        # Apply filters
        if symbol:
            query = query.where(self.signals.c.symbol == symbol)
        
        if days_back > 0:
            cutoff_date = datetime.now().replace(
                hour=0, minute=0, second=0, microsecond=0
            ) - pd.Timedelta(days=days_back)
            query = query.where(self.signals.c.created_at >= cutoff_date)
        
        if min_confidence:
            query = query.where(self.signals.c.confidence >= min_confidence)
        
        if active_only:
            query = query.where(self.signals.c.is_active == True)
        
        # Order by quality score and creation time
        query = query.order_by(
            self.signals.c.quality_score.desc(),
            self.signals.c.created_at.desc()
        )
        
        with engine.connect() as conn:
            results = conn.execute(query).fetchall()
            return [dict(row._mapping) for row in results]
    
    def update_signal_outcome(
        self,
        signal_id: str,
        outcome: str,
        outcome_pips: float
    ):
        """Update signal outcome.
        
        Args:
            signal_id: Signal ID
            outcome: WIN/LOSS/PENDING
            outcome_pips: Pip result
        """
        engine = self.connect()
        
        with engine.begin() as conn:
            conn.execute(
                update(self.signals)
                .where(self.signals.c.signal_id == signal_id)
                .values(
                    outcome=outcome,
                    outcome_pips=outcome_pips,
                    outcome_updated_at=datetime.now()
                )
            )
        
        logger.info(f"Updated signal {signal_id}: {outcome} ({outcome_pips:+.1f} pips)")
    
    def get_performance_summary(self, days_back: int = 30) -> Dict:
        """Get performance summary.
        
        Args:
            days_back: Number of days to analyze
            
        Returns:
            Performance summary
        """
        engine = self.connect()
        
        cutoff_date = datetime.now() - pd.Timedelta(days=days_back)
        
        with engine.connect() as conn:
            # Get completed signals
            results = conn.execute(
                select(self.signals)
                .where(self.signals.c.created_at >= cutoff_date)
                .where(self.signals.c.outcome.in_(["WIN", "LOSS"]))
            ).fetchall()
            
            signals = [dict(row._mapping) for row in results]
        
        if not signals:
            return {"total_signals": 0}
        
        wins = [s for s in signals if s["outcome"] == "WIN"]
        losses = [s for s in signals if s["outcome"] == "LOSS"]
        
        summary = {
            "total_signals": len(signals),
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": len(wins) / len(signals) * 100,
            "total_pips": sum(s["outcome_pips"] for s in signals),
            "avg_win_pips": sum(s["outcome_pips"] for s in wins) / len(wins) if wins else 0,
            "avg_loss_pips": sum(s["outcome_pips"] for s in losses) / len(losses) if losses else 0,
            "profit_factor": abs(sum(s["outcome_pips"] for s in wins) / sum(s["outcome_pips"] for s in losses)) if losses else float('inf'),
            "by_symbol": {}
        }
        
        # Performance by symbol
        for symbol in set(s["symbol"] for s in signals):
            symbol_signals = [s for s in signals if s["symbol"] == symbol]
            symbol_wins = [s for s in symbol_signals if s["outcome"] == "WIN"]
            
            summary["by_symbol"][symbol] = {
                "signals": len(symbol_signals),
                "wins": len(symbol_wins),
                "win_rate": len(symbol_wins) / len(symbol_signals) * 100,
                "total_pips": sum(s["outcome_pips"] for s in symbol_signals)
            }
        
        return summary
    
    def _send_notifications_for_new_signals(self, signals: List[Dict], signal_ids: List[int]):
        """Send Telegram notifications for newly saved signals.
        
        Args:
            signals: List of signal dictionaries that were saved
            signal_ids: List of database IDs for the saved signals
        """
        if not signal_ids:
            return
        
        try:
            import pytz
            singapore_tz = pytz.timezone('Asia/Singapore')
            
            # Collect SCALP signals for summary
            scalp_signals_for_summary = []
            
            # Send notifications for each new signal with 70%+ confidence
            for i, signal_id in enumerate(signal_ids):
                if i < len(signals):
                    signal = signals[i].copy()
                    signal["id"] = signal_id
                    
                    # Only send notifications for high-quality signals (70%+ confidence)
                    if signal.get('confidence', 0) >= 70:
                        signal_type = signal.get('signal_type', '').lower()
                        
                        if signal_type == 'scalp':
                            # For SCALP signals: only collect for summary, don't send individual notifications
                            scalp_signals_for_summary.append(signal)
                            # Mark as notified since we'll send summary
                            self._mark_signal_as_notified(signal_id)
                            singapore_time = datetime.now(singapore_tz).strftime('%Y-%m-%d %H:%M:%S SGT')
                            logger.info(f"SCALP signal {signal['symbol']} {signal['direction']} collected for summary at {singapore_time}")
                        elif signal_type == 'day':
                            # For DAY signals: skip individual notifications (handled by scheduler)
                            self._mark_signal_as_notified(signal_id)
                            singapore_time = datetime.now(singapore_tz).strftime('%Y-%m-%d %H:%M:%S SGT')
                            logger.info(f"DAY signal {signal['symbol']} {signal['direction']} - notifications handled by scheduler at {singapore_time}")
                        else:
                            # For SWING signals: send individual notifications as before
                            success = send_signal_notification(signal)
                            
                            if success:
                                # Mark signal as notified
                                self._mark_signal_as_notified(signal_id)
                                singapore_time = datetime.now(singapore_tz).strftime('%Y-%m-%d %H:%M:%S SGT')
                                logger.info(f"Telegram notification sent for {signal['symbol']} {signal['direction']} signal at {singapore_time}")
                            else:
                                logger.debug(f"Telegram notification failed for signal {signal_id}")
                    else:
                        logger.debug(f"Signal {signal_id} confidence {signal.get('confidence', 0):.1f}% below notification threshold (70%)")
            
            # Send SCALP summary if we have SCALP signals (only once per batch)
            if scalp_signals_for_summary:
                logger.info(f"Preparing to send SCALP summary for {len(scalp_signals_for_summary)} signals from this batch")
                self._send_scalp_summary(scalp_signals_for_summary)
            else:
                logger.debug("No SCALP signals in this batch - no summary to send")
        
        except Exception as e:
            logger.error(f"Error sending Telegram notifications: {e}")
    
    def _send_scalp_summary(self, scalp_signals: List[Dict]):
        """Send SCALP signals summary table (once per batch).
        
        Args:
            scalp_signals: List of SCALP signal dictionaries from current batch
        """
        try:
            from smc_signals.notifications.telegram import get_notifier
            
            notifier = get_notifier()
            if notifier.enabled and scalp_signals:
                # Log the batch being processed
                signal_info = [(s.get('symbol', 'N/A'), s.get('direction', 'N/A')) for s in scalp_signals]
                logger.info(f"Sending single SCALP summary for batch: {signal_info}")
                
                # Wait a moment before sending summary
                import time
                time.sleep(2)
                
                # Send summary (single message for entire batch)
                results = notifier.send_scalp_summary(scalp_signals)
                
                if results:
                    logger.info(f"✅ SCALP summary sent successfully for {len(scalp_signals)} signals in one message")
                else:
                    logger.debug("❌ SCALP summary notification failed")
            else:
                logger.debug("SCALP summary not sent - notifier disabled or no signals")
                    
        except Exception as e:
            logger.error(f"Error sending SCALP summary: {e}")
    
    def _mark_signal_as_notified(self, signal_id: int):
        """Mark a signal as notified in the database.
        
        Args:
            signal_id: Database signal ID
        """
        try:
            engine = self.connect()
            
            with engine.begin() as conn:
                conn.execute(
                    update(self.signals)
                    .where(self.signals.c.id == signal_id)
                    .values(notified_at=datetime.now())
                )
        
        except Exception as e:
            logger.error(f"Failed to mark signal {signal_id} as notified: {e}")
    
    def get_unnotified_signals(self, limit: int = 10) -> List[Dict]:
        """Get signals that haven't been notified yet.
        
        Args:
            limit: Maximum number of signals to return
            
        Returns:
            List of unnotified signal dictionaries
        """
        engine = self.connect()
        
        with engine.connect() as conn:
            results = conn.execute(
                select(self.signals)
                .where(self.signals.c.notified_at.is_(None))
                .where(self.signals.c.is_active == True)
                .order_by(self.signals.c.created_at.desc())
                .limit(limit)
            ).fetchall()
            
            return [dict(row._mapping) for row in results]
    
    def send_pending_notifications(self) -> int:
        """Send notifications for any pending unnotified signals.
        
        Returns:
            Number of notifications sent
        """
        unnotified_signals = self.get_unnotified_signals()
        sent_count = 0
        
        for signal in unnotified_signals:
            try:
                success = send_signal_notification(signal)
                
                if success:
                    self._mark_signal_as_notified(signal["id"])
                    sent_count += 1
                    logger.info(f"Sent pending notification for signal {signal['id']}")
                
            except Exception as e:
                logger.error(f"Failed to send pending notification for signal {signal['id']}: {e}")
        
        if sent_count > 0:
            logger.info(f"Sent {sent_count} pending Telegram notifications")
        
        return sent_count
    
    def _create_signal_id(self, signal: Dict) -> str:
        """Create unique signal ID."""
        setup_index = signal.get('setup_index', 0)
        model_version = signal.get('model_version', 'unknown')
        return f"{signal['symbol']}_{signal['direction']}_{setup_index}_{model_version}"
    
    def _extract_setup_data(self, signal: Dict) -> Dict:
        """Extract setup-specific data for storage."""
        return {
            "setup_index": signal.get("setup_index"),
            "round_number_proximity": signal.get("round_number_proximity", 0)
        }


# Global database instance
db = DatabaseManager()