"""
DAY Signal Generator
Main entry point for day signal generation with 4H context and 1H execution.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pytz
from pathlib import Path

from smc_signals.config import Settings
from smc_signals.data.fetch import load_ohlcv
from smc_signals.day.patterns import DayPatternDetector
from smc_signals.ml.predict import predict_setups
from smc_signals.utils.logging import setup_logger
from smc_signals.accuracy.enhancer import AccuracyEnhancer
from smc_signals.accuracy.filter import SignalFilter


class DaySignalGenerator:
    """Generates day trading signals using 4H context and 1H execution timeframes."""
    
    def __init__(self, config: Settings):
        self.config = config
        self.pattern_detector = DayPatternDetector()
        self.accuracy_enhancer = AccuracyEnhancer()
        self.signal_filter = SignalFilter()
        self.logger = setup_logger(__name__)
        
    def generate_signals(self, symbols: List[str] = None, min_confidence: float = 0.70) -> List[Dict[str, Any]]:
        """
        Generate day trading signals for given symbols.
        
        Args:
            symbols: List of symbols to analyze. If None, uses default symbols.
            min_confidence: Minimum confidence threshold for signals (default 0.70 for day trading)
            
        Returns:
            List of day trading signals above confidence threshold
        """
        if symbols is None:
            symbols = [
                'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X', 
                'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X', 'BZ=F'  # BZ=F is Brent Oil (GLD gold removed due to margin constraints)
            ]
        
        all_signals = []
        
        for symbol in symbols:
            try:
                self.logger.info(f"Generating DAY signals for {symbol}")
                
                # Load 4H context and 1H execution data
                data_4h = self._load_day_data(symbol, '4h')
                data_1h = self._load_day_data(symbol, '1h')
                
                if data_4h is None or data_1h is None:
                    self.logger.warning(f"No data available for {symbol}")
                    continue
                
                # Detect patterns with multi-timeframe analysis
                pattern_signals = self.pattern_detector.detect_patterns(data_4h, data_1h, symbol)
                
                # Score signals with enhanced accuracy system
                scored_signals = self._score_signals_enhanced(pattern_signals, data_4h, data_1h)
                
                # Apply comprehensive filtering
                filtered_signals = self.signal_filter.filter_signals(scored_signals, 'DAY')
                
                # Apply confidence threshold as final filter
                filtered_signals = [s for s in filtered_signals if s.get('confidence', 0) >= min_confidence * 100]
                
                all_signals.extend(filtered_signals)
                
                self.logger.info(f"Generated {len(filtered_signals)} DAY signals for {symbol}")
                
            except Exception as e:
                self.logger.error(f"Error generating DAY signals for {symbol}: {e}")
                continue
        
        # Sort by confidence
        all_signals.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        return all_signals
    
    def _load_day_data(self, symbol: str, timeframe: str) -> Optional[pd.DataFrame]:
        """Load data for day trading (4H context or 1H execution)."""
        try:
            if timeframe == '4h':
                # Load last 14 days of 4-hour bars for context (84 bars)
                data = load_ohlcv(symbol, interval='4h', lookback_days=14)
                if data is not None and len(data) > 84:
                    data = data.tail(84)
            elif timeframe == '1h':
                # Load last 7 days of 1-hour bars for execution (168 bars)
                data = load_ohlcv(symbol, interval='1h', lookback_days=7)
                if data is not None and len(data) > 168:
                    data = data.tail(168)
            else:
                return None
            
            if data is None or len(data) < 20:
                return None
            
            # Ensure required columns
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            if not all(col in data.columns for col in required_cols):
                return None
            
            return data
            
        except Exception as e:
            self.logger.error(f"Error loading {timeframe} data for {symbol}: {e}")
            return None
    
    def _score_signals(self, signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Score signals using ML model and confluence analysis."""
        if not signals:
            return signals
        
        scored_signals = []
        
        for signal in signals:
            try:
                # Add confluence-based confidence
                base_confidence = signal.get('confluence_score', 0.6) * 100
                
                # Try to use ML model for additional scoring
                try:
                    # For now, use pattern-based scoring with confluence
                    # TODO: Integrate with existing ML model if needed
                    confidence = base_confidence
                except Exception as e:
                    self.logger.debug(f"ML scoring failed for signal: {e}")
                    confidence = base_confidence
                
                # Ensure confidence is reasonable for day trading (higher threshold)
                confidence = max(60, min(95, confidence))
                
                signal['confidence'] = confidence
                signal['raw_probability'] = confidence / 100
                signal['calibrated_probability'] = confidence / 100
                signal['binary_prediction'] = 1 if confidence >= 70 else 0
                signal['model_version'] = 'day-pattern-v1.0'
                
                # Add day-specific fields
                signal.setdefault('setup_type', signal.get('pattern', 'Unknown'))
                signal.setdefault('confluence_score', signal.get('confluence_score', 0.6))
                signal.setdefault('quality_score', confidence / 10)  # 6.0 to 9.5 range
                signal.setdefault('session', self._get_trading_session())
                signal.setdefault('market_structure', 'Day')
                signal.setdefault('timeframe', '1h')
                signal.setdefault('context_timeframe', '4h')
                
                # Add validity period (6 hours for day trading)
                signal['valid_until'] = self._calculate_validity_period(6)
                signal['signal_type'] = 'DAY'
                
                # Calculate risk metrics with 2R default
                self._add_risk_metrics(signal)
                
                scored_signals.append(signal)
                
            except Exception as e:
                self.logger.error(f"Error scoring signal: {e}")
                continue
        
        return scored_signals
    
    def _score_signals_enhanced(self, signals: List[Dict[str, Any]], 
                              data_4h: pd.DataFrame, data_1h: pd.DataFrame) -> List[Dict[str, Any]]:
        """Enhanced signal scoring with accuracy improvement system."""
        if not signals:
            return signals
        
        enhanced_signals = []
        
        for signal in signals:
            try:
                # First apply base scoring
                base_confidence = signal.get('confluence_score', 0.6) * 100
                signal['confidence'] = max(60, min(95, base_confidence))
                
                # Add base signal fields
                signal.setdefault('setup_type', signal.get('pattern', 'Unknown'))
                signal.setdefault('confluence_score', signal.get('confluence_score', 0.6))
                signal.setdefault('quality_score', signal['confidence'] / 10)
                signal.setdefault('session', self._get_trading_session())
                signal.setdefault('market_structure', 'Day')
                signal.setdefault('timeframe', '1h')
                signal.setdefault('context_timeframe', '4h')
                signal['valid_until'] = self._calculate_validity_period(6)
                signal['signal_type'] = 'DAY'
                signal.setdefault('raw_probability', signal['confidence'] / 100)
                signal.setdefault('calibrated_probability', signal['confidence'] / 100)
                signal.setdefault('binary_prediction', 1 if signal['confidence'] >= 70 else 0)
                signal.setdefault('model_version', 'day-enhanced-v2.0')
                
                # Apply accuracy enhancement
                enhanced_signal = self.accuracy_enhancer.enhance_signal_accuracy(
                    signal.copy(), data_4h, data_1h)
                
                # Calculate risk metrics
                self._add_risk_metrics(enhanced_signal)
                
                enhanced_signals.append(enhanced_signal)
                
                self.logger.debug(f"Enhanced signal confidence: {signal['confidence']:.1f}% -> {enhanced_signal['confidence']:.1f}%")
                
            except Exception as e:
                self.logger.error(f"Error enhancing signal: {e}")
                # Fall back to basic scoring
                scored_signal = self._score_signals([signal])
                if scored_signal:
                    enhanced_signals.extend(scored_signal)
        
        return enhanced_signals
    
    def _calculate_validity_period(self, hours: int) -> datetime:
        """Calculate signal validity period."""
        singapore_tz = pytz.timezone('Asia/Singapore')
        now = datetime.now(singapore_tz)
        valid_until = now + timedelta(hours=hours)
        # Return naive datetime for SQLite compatibility
        return valid_until.replace(tzinfo=None)
    
    def _create_day_features(self, signal: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Create feature vector for ML scoring of day signals."""
        try:
            # Basic day trading features
            features = {
                'timeframe_4h': 1.0 if signal.get('context_timeframe') == '4h' else 0.0,
                'timeframe_1h': 1.0 if signal.get('timeframe') == '1h' else 0.0,
                'direction_long': 1.0 if signal.get('direction') == 'LONG' else 0.0,
                'direction_short': 1.0 if signal.get('direction') == 'SHORT' else 0.0,
                'risk_reward': signal.get('risk_reward', 2.0),
                'confluence_score': signal.get('confluence_score', 0.6),
            }
            
            # Pattern-based features for day trading
            pattern = signal.get('pattern', '')
            pattern_features = {
                'pattern_double_top': 1.0 if 'double_top' in pattern else 0.0,
                'pattern_double_bottom': 1.0 if 'double_bottom' in pattern else 0.0,
                'pattern_head_shoulders': 1.0 if 'head_shoulders' in pattern else 0.0,
                'pattern_triangle': 1.0 if 'triangle' in pattern else 0.0,
                'pattern_wedge': 1.0 if 'wedge' in pattern else 0.0,
                'pattern_flag': 1.0 if 'flag' in pattern else 0.0,
                'pattern_trendline': 1.0 if 'trendline' in pattern else 0.0,
                'pattern_smc': 1.0 if any(p in pattern for p in ['liquidity', 'breaker', 'fvg', 'bos', 'choch']) else 0.0,
            }
            features.update(pattern_features)
            
            # Confluence features
            confluence_factors = signal.get('confluence_factors', [])
            confluence_features = {
                'confluence_trendline': 1.0 if 'trendline' in confluence_factors else 0.0,
                'confluence_smc': 1.0 if 'smc' in confluence_factors else 0.0,
                'confluence_price_action': 1.0 if 'price_action' in confluence_factors else 0.0,
                'confluence_count': len(confluence_factors),
            }
            features.update(confluence_features)
            
            # Risk-based features
            entry = signal.get('entry_price', 0)
            sl = signal.get('stop_loss', 0)
            tp = signal.get('take_profit', 0)
            
            if entry > 0 and sl > 0 and tp > 0:
                if signal.get('direction') == 'LONG':
                    risk_pct = (entry - sl) / entry * 100
                    reward_pct = (tp - entry) / entry * 100
                else:
                    risk_pct = (sl - entry) / entry * 100
                    reward_pct = (entry - tp) / entry * 100
                
                features.update({
                    'risk_percentage': min(3.0, max(0.5, risk_pct)),  # Day trading typically 0.5-3%
                    'reward_percentage': min(6.0, max(1.0, reward_pct)),  # 2R target
                })
            
            return features
            
        except Exception as e:
            self.logger.debug(f"Error creating day features: {e}")
            return None
    
    def _add_risk_metrics(self, signal: Dict[str, Any]) -> None:
        """Add risk management metrics to signal with 2R default."""
        try:
            entry = signal.get('entry_price', 0)
            sl = signal.get('stop_loss', 0) 
            tp = signal.get('take_profit', 0)
            direction = signal.get('direction', 'LONG')
            
            # Default to 2R if not specified for day trading
            default_rr = 2.0
            
            if entry > 0 and sl > 0:
                # Calculate or set take profit with 2R default
                if tp <= 0 or tp == entry:
                    if direction == 'LONG':
                        tp = entry + (entry - sl) * default_rr
                    else:
                        tp = entry - (sl - entry) * default_rr
                    signal['take_profit'] = tp
                
                # Calculate pip values
                symbol = signal.get('symbol', '')
                if 'JPY' in symbol:
                    pip_factor = 0.01
                else:
                    pip_factor = 0.0001
                
                if direction == 'LONG':
                    sl_pips = (entry - sl) / pip_factor
                    tp_pips = (tp - entry) / pip_factor
                    risk_pct = (entry - sl) / entry * 100
                    reward_pct = (tp - entry) / entry * 100
                    rr_ratio = (tp - entry) / (entry - sl) if (entry - sl) > 0 else default_rr
                else:
                    sl_pips = (sl - entry) / pip_factor
                    tp_pips = (entry - tp) / pip_factor
                    risk_pct = (sl - entry) / entry * 100
                    reward_pct = (entry - tp) / entry * 100
                    rr_ratio = (entry - tp) / (sl - entry) if (sl - entry) > 0 else default_rr
                
                # Update signal with risk metrics
                signal.update({
                    'sl_pips': round(sl_pips, 1),
                    'tp_pips': round(tp_pips, 1),
                    'risk_percentage': round(risk_pct, 2),
                    'reward_percentage': round(reward_pct, 2),
                    'risk_reward': round(rr_ratio, 1),
                    'rr_ratio': round(rr_ratio, 1),
                    'breakeven_win_rate': round(100 / (1 + rr_ratio), 1),
                })
                
                # Add day-specific reasoning
                pattern = signal.get('pattern', 'confluence pattern')
                confluence_factors = signal.get('confluence_factors', [])
                confluence_desc = ', '.join(confluence_factors) if confluence_factors else 'multi-timeframe analysis'
                
                signal['entry_reason'] = f"DAY {pattern} with {confluence_desc}"
                signal['sl_reason'] = f"Structure-based SL: {sl_pips:.1f} pips"
                signal['tp_reason'] = f"Target: {tp_pips:.1f} pips ({rr_ratio:.1f}R)"
                signal['reasoning'] = f"4H context confirms {pattern} setup with {confluence_desc}. 1H execution with {rr_ratio:.1f}R target over 6-hour validity period."
                
        except Exception as e:
            self.logger.debug(f"Error adding risk metrics: {e}")
    
    def _get_trading_session(self) -> str:
        """Get current trading session."""
        singapore_tz = pytz.timezone('Asia/Singapore')
        now = datetime.now(singapore_tz)
        hour = now.hour
        
        if 0 <= hour < 8:
            return 'ASIA'
        elif 8 <= hour < 16:
            return 'LONDON'
        elif 16 <= hour < 24:
            return 'NY'
        else:
            return 'SYDNEY'