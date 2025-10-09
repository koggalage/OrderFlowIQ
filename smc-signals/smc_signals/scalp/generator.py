"""
SCALP Signal Generator
Main entry point for scalp signal generation with enhanced quality gates.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pytz
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from smc_signals.config import Settings
from smc_signals.data.fetch import load_ohlcv
from smc_signals.scalp.patterns import ScalpPatternDetector
from scalp_ml_predictor import predict_scalp_signals
from scalp_quality_gates import ScalpQualityGates, ScalpSignalSuppressor
from scalp_bid_ask_calculator import ScalpBidAskCalculator
from smc_signals.utils.logging import setup_logger
from smc_signals.accuracy.enhancer import AccuracyEnhancer
from smc_signals.accuracy.filter import SignalFilter


class ScalpSignalGenerator:
    """Generates high-quality scalp signals with enhanced quality gates."""
    
    def __init__(self, config: Settings):
        self.config = config
        self.pattern_detector = ScalpPatternDetector()
        self.accuracy_enhancer = AccuracyEnhancer()
        self.signal_filter = SignalFilter()
        self.quality_gates = ScalpQualityGates()
        self.signal_suppressor = ScalpSignalSuppressor()
        self.bid_ask_calculator = ScalpBidAskCalculator()
        self.logger = setup_logger(__name__)
        
        # Enhanced quality thresholds
        self.default_min_confidence = 0.70  # Raised to 70% for quality
        self.max_signals_per_symbol = 1  # Limit to highest quality signal per symbol
        
    def generate_signals(self, symbols: List[str] = None, min_confidence: float = None) -> List[Dict[str, Any]]:
        """
        Generate high-quality scalp signals with comprehensive quality gates.
        
        Args:
            symbols: List of symbols to analyze. If None, uses default symbols.
            min_confidence: Minimum confidence threshold (default: 70%)
            
        Returns:
            List of high-quality scalp signals above confidence threshold
        """
        if symbols is None:
            symbols = [
                'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X', 
                'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X'  # Scalp-optimized symbols
            ]
        
        if min_confidence is None:
            min_confidence = self.default_min_confidence
        
        all_signals = []
        
        for symbol in symbols:
            try:
                self.logger.info(f"Generating high-quality SCALP signals for {symbol}")
                
                # Load 5min and 1min data for comprehensive analysis
                data_5m = self._load_scalp_data(symbol, '5m')
                data_1m = self._load_scalp_data(symbol, '1m')  # For micro confirmation
                
                if data_5m is None:
                    self.logger.warning(f"No 5m data available for {symbol}")
                    continue
                
                # Generate initial ML signals
                ml_signals = predict_scalp_signals(data_5m, symbol, min_confidence * 0.8)  # Lower initial threshold
                
                if not ml_signals:
                    self.logger.debug(f"No initial ML signals for {symbol}")
                    continue
                
                # Apply quality gates to each signal
                quality_signals = []
                
                for signal in ml_signals:
                    # Enhanced signal processing
                    enhanced_signal = self._enhance_scalp_signal_v2(signal, data_5m, data_1m)
                    
                    # Apply comprehensive quality gates
                    passes_quality, quality_metrics = self.quality_gates.evaluate_signal_quality(
                        enhanced_signal, data_5m, data_1m
                    )
                    
                    if passes_quality:
                        # Add quality metrics to signal
                        enhanced_signal['quality_metrics'] = quality_metrics
                        enhanced_signal['confluence_score'] = quality_metrics.overall_score
                        
                        # Calculate realistic bid/ask aware outcome
                        realistic_outcome = self.bid_ask_calculator.calculate_realistic_outcome(
                            enhanced_signal, data_5m
                        )
                        
                        if realistic_outcome:
                            enhanced_signal['realistic_outcome'] = realistic_outcome
                            enhanced_signal['execution_quality'] = realistic_outcome.get('execution_quality', 'Unknown')
                            enhanced_signal['realistic_rr'] = realistic_outcome.get('risk_reward_realistic', 0)
                        
                        # Adjust confidence based on quality
                        original_confidence = enhanced_signal.get('confidence', 50)
                        quality_adjusted_confidence = (original_confidence * 0.7) + (quality_metrics.overall_score * 30)
                        enhanced_signal['confidence'] = min(95, quality_adjusted_confidence)
                        
                        # Check if it meets final confidence threshold
                        if enhanced_signal['confidence'] >= min_confidence * 100:
                            quality_signals.append(enhanced_signal)
                
                # Apply signal suppression (keep only highest quality per symbol)
                if quality_signals:
                    # Sort by confidence and take best signal
                    quality_signals.sort(key=lambda x: x.get('confidence', 0), reverse=True)
                    best_signal = quality_signals[0]
                    
                    # Check suppression
                    if not self.signal_suppressor.should_suppress_signal(best_signal):
                        all_signals.append(best_signal)
                        self.logger.info(f"✅ High-quality scalp signal accepted for {symbol}: {best_signal['confidence']:.1f}%")
                    else:
                        self.logger.debug(f"Signal suppressed for {symbol} due to recent similar signal")
                
            except Exception as e:
                self.logger.error(f"Error generating SCALP signals for {symbol}: {e}")
                continue
        
        # Final sorting by confidence
        all_signals.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        self.logger.info(f"Generated {len(all_signals)} high-quality SCALP signals (min confidence: {min_confidence*100:.0f}%)")
        
        return all_signals
    
    def _load_scalp_data(self, symbol: str, timeframe: str) -> Optional[pd.DataFrame]:
        """Load data for enhanced scalping analysis."""
        try:
            if timeframe == '5m':
                # Load last 3 days of 5-minute bars for scalping
                data = load_ohlcv(symbol, interval='5m', lookback_days=3)
                if data is not None and len(data) > 50:
                    data = data.tail(200)  # Last 200 bars (~16 hours)
            elif timeframe == '1m':
                # Load 1-minute data for micro confirmation
                data = load_ohlcv(symbol, interval='1m', lookback_days=1)
                if data is not None and len(data) > 50:
                    data = data.tail(100)  # Last 100 1m bars
            else:
                # Fallback for other timeframes
                data = load_ohlcv(symbol, interval='5m', lookback_days=1)
            
            return data
            
        except Exception as e:
            self.logger.error(f"Error loading data for {symbol}: {e}")
            return None
    
    def _enhance_scalp_signal_v2(self, signal: Dict, data_5m: pd.DataFrame, 
                                data_1m: Optional[pd.DataFrame] = None) -> Dict:
        """Enhanced signal processing with quality improvements."""
        try:
            current_bar = data_5m.iloc[-1]
            symbol = signal.get('symbol', '')
            
            # Add market context
            signal['current_price'] = current_bar['close']
            signal['volume'] = current_bar.get('volume', 0)
            signal['timestamp'] = datetime.now().isoformat()
            
            # Enhanced session information
            current_hour = pd.to_datetime(current_bar.name).hour
            signal['session'] = self._get_session_by_hour(current_hour)
            signal['session_strength'] = self._get_session_strength(current_hour)
            signal['session_quality'] = self._get_session_quality_for_symbol(symbol, current_hour)
            
            # Enhanced market structure analysis
            signal['trend_5m'] = self._get_short_term_trend(data_5m, 5)
            signal['trend_12m'] = self._get_short_term_trend(data_5m, 12)
            signal['structure_strength'] = self._calculate_structure_strength(data_5m)
            
            # Volatility and spread analysis
            signal['current_atr'] = self._calculate_current_atr(data_5m)
            signal['atr_ratio'] = self._calculate_atr_ratio(data_5m)
            signal['estimated_spread'] = self._estimate_spread_for_symbol(symbol)
            
            # Enhanced risk management with bid/ask awareness
            signal = self._apply_enhanced_risk_management(signal, data_5m)
            
            # Path analysis
            signal['path_resistance'] = self._analyze_path_to_target(signal, data_5m)
            
            # Micro confirmation if 1m data available
            if data_1m is not None:
                signal['micro_confirmation'] = self._get_micro_confirmation(signal, data_1m)
            else:
                signal['micro_confirmation'] = 'N/A'
            
            # Entry type recommendation
            signal['entry_type'] = self._recommend_entry_type(signal, data_5m, data_1m)
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Error enhancing signal: {e}")
            return signal
    
    def _apply_enhanced_risk_management(self, signal: Dict, data: pd.DataFrame) -> Dict:
        """Apply enhanced risk management with bid/ask awareness."""
        try:
            symbol = signal.get('symbol', '')
            entry_price = signal.get('entry_price', 0)
            direction = signal.get('direction', 'LONG')
            
            # Calculate ATR for dynamic SL/TP
            atr = self._calculate_current_atr(data)
            pip_value = 0.0001 if 'JPY' not in symbol else 0.01
            
            # Enhanced SL calculation (tighter for scalping but not too tight)
            min_sl_pips = 8   # Minimum 8 pips
            max_sl_pips = 15  # Maximum 15 pips for scalping
            
            # Base SL on ATR but constrain to scalp range
            atr_sl_pips = (atr / pip_value) * 0.7  # 70% of ATR
            sl_pips = max(min_sl_pips, min(max_sl_pips, atr_sl_pips))
            
            # Enhanced TP calculation with path analysis
            # Default 2R but allow 3R only if path is clear
            path_clearance = signal.get('path_resistance', 0.7)
            
            if path_clearance >= 0.8:
                tp_ratio = 3.0  # 3R when path is very clear
            elif path_clearance >= 0.7:
                tp_ratio = 2.5  # 2.5R when path is reasonably clear
            else:
                tp_ratio = 2.0  # Conservative 2R
            
            tp_pips = sl_pips * tp_ratio
            
            # Apply bid/ask awareness for precise levels
            spread_pips = self._estimate_spread_for_symbol(symbol)
            
            if direction == 'LONG':
                # Long: SL on ask side (higher), TP on bid side (lower)
                stop_loss = entry_price - ((sl_pips + spread_pips/2) * pip_value)
                take_profit = entry_price + ((tp_pips - spread_pips/2) * pip_value)
            else:
                # Short: SL on bid side (lower), TP on ask side (higher)  
                stop_loss = entry_price + ((sl_pips + spread_pips/2) * pip_value)
                take_profit = entry_price - ((tp_pips - spread_pips/2) * pip_value)
            
            # Update signal with enhanced risk management
            signal.update({
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'sl_pips': round(sl_pips, 1),
                'tp_pips': round(tp_pips, 1),
                'risk_reward': round(tp_ratio, 1),
                'atr_based_sl': True,
                'bid_ask_adjusted': True,
                'spread_pips': round(spread_pips, 1)
            })
            
            # Add management hints
            if tp_ratio >= 2.5:
                signal['management_hint'] = f"Consider partial at +{sl_pips:.0f} pips (1R) then BE"
            else:
                signal['management_hint'] = "Hold to full TP or SL"
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Error applying enhanced risk management: {e}")
            return signal
    
    def _calculate_current_atr(self, data: pd.DataFrame) -> float:
        """Calculate current ATR for dynamic risk management."""
        try:
            if len(data) < 14:
                return data['close'].iloc[-1] * 0.002  # 0.2% fallback
            
            high = data['high']
            low = data['low']
            close = data['close']
            
            tr1 = high - low
            tr2 = np.abs(high - close.shift())
            tr3 = np.abs(low - close.shift())
            
            true_range = np.maximum(tr1, np.maximum(tr2, tr3))
            atr = true_range.rolling(14).mean().iloc[-1]
            
            return atr if not pd.isna(atr) else data['close'].iloc[-1] * 0.002
            
        except Exception as e:
            self.logger.error(f"Error calculating ATR: {e}")
            return data['close'].iloc[-1] * 0.002
    
    def _calculate_atr_ratio(self, data: pd.DataFrame) -> float:
        """Calculate current ATR ratio vs average."""
        try:
            if len(data) < 50:
                return 1.0
            
            current_atr = self._calculate_current_atr(data)
            avg_atr = data['close'].rolling(50).std().mean() * 2  # Approximation
            
            if avg_atr == 0:
                return 1.0
            
            return current_atr / avg_atr
            
        except Exception as e:
            self.logger.error(f"Error calculating ATR ratio: {e}")
            return 1.0
    
    def _calculate_structure_strength(self, data: pd.DataFrame) -> float:
        """Calculate structure strength score."""
        try:
            recent_bars = data.tail(10)
            
            if len(recent_bars) < 5:
                return 0.5
            
            # Analyze displacement and body strength
            max_displacement = 0
            strong_bodies = 0
            
            for _, bar in recent_bars.iterrows():
                range_size = bar['high'] - bar['low']
                body_size = abs(bar['close'] - bar['open'])
                
                max_displacement = max(max_displacement, range_size)
                
                # Strong body if > 60% of range
                if body_size > range_size * 0.6:
                    strong_bodies += 1
            
            # Normalize scores
            displacement_score = min(1.0, max_displacement / (data['close'].iloc[-1] * 0.01))
            body_strength_score = strong_bodies / len(recent_bars)
            
            return (displacement_score + body_strength_score) / 2
            
        except Exception as e:
            self.logger.error(f"Error calculating structure strength: {e}")
            return 0.5
    
    def _estimate_spread_for_symbol(self, symbol: str) -> float:
        """Estimate spread in pips for symbol."""
        spreads = {
            'EURUSD=X': 0.5, 'GBPUSD=X': 0.8, 'USDJPY=X': 0.7,
            'USDCHF=X': 1.0, 'AUDUSD=X': 0.8, 'USDCAD=X': 1.2,
            'NZDUSD=X': 1.5, 'EURJPY=X': 1.0, 'GBPJPY=X': 1.5
        }
        return spreads.get(symbol, 1.5)
    
    def _analyze_path_to_target(self, signal: Dict, data: pd.DataFrame) -> float:
        """Analyze path clearance to target."""
        try:
            entry_price = signal.get('entry_price', 0)
            take_profit = signal.get('take_profit', 0)
            direction = signal.get('direction', 'LONG')
            
            if entry_price == 0 or take_profit == 0:
                return 0.7
            
            recent_bars = data.tail(50)  # Look at more history
            obstacles = 0
            
            # More sophisticated resistance/support detection
            if direction == 'LONG':
                for _, bar in recent_bars.iterrows():
                    high = bar['high']
                    if entry_price < high < take_profit:
                        # Check significance of this level
                        touches = sum(1 for _, b in recent_bars.iterrows() 
                                    if abs(b['high'] - high) / high < 0.0005)
                        if touches >= 3:  # More stringent criteria
                            obstacles += 1
            else:
                for _, bar in recent_bars.iterrows():
                    low = bar['low']
                    if take_profit < low < entry_price:
                        touches = sum(1 for _, b in recent_bars.iterrows() 
                                    if abs(b['low'] - low) / low < 0.0005)
                        if touches >= 3:
                            obstacles += 1
            
            # Return clearance score
            if obstacles == 0:
                return 1.0
            elif obstacles == 1:
                return 0.8
            elif obstacles == 2:
                return 0.6
            else:
                return 0.4
                
        except Exception as e:
            self.logger.error(f"Error analyzing path: {e}")
            return 0.7
    
    def _get_micro_confirmation(self, signal: Dict, data_1m: pd.DataFrame) -> str:
        """Get micro confirmation status from 1m data."""
        try:
            if len(data_1m) < 5:
                return "Insufficient data"
            
            recent_1m = data_1m.tail(5)
            direction = signal.get('direction', 'LONG')
            
            # Look for confirmation patterns
            confirmations = []
            
            for _, bar in recent_1m.iterrows():
                if direction == 'LONG':
                    # Look for bullish confirmation
                    if bar['close'] > bar['open']:
                        lower_shadow = bar['open'] - bar['low']
                        body = bar['close'] - bar['open']
                        if lower_shadow > body * 1.5:
                            confirmations.append("Strong rejection")
                        elif bar['close'] > bar['open']:
                            confirmations.append("Bullish close")
                else:
                    # Look for bearish confirmation
                    if bar['close'] < bar['open']:
                        upper_shadow = bar['high'] - bar['open']
                        body = bar['open'] - bar['close']
                        if upper_shadow > body * 1.5:
                            confirmations.append("Strong rejection")
                        elif bar['close'] < bar['open']:
                            confirmations.append("Bearish close")
            
            if len(confirmations) >= 2:
                return "Strong confirmation"
            elif len(confirmations) == 1:
                return "Moderate confirmation"
            else:
                return "No clear confirmation"
                
        except Exception as e:
            self.logger.error(f"Error getting micro confirmation: {e}")
            return "Error in analysis"
    
    def _recommend_entry_type(self, signal: Dict, data_5m: pd.DataFrame, 
                             data_1m: Optional[pd.DataFrame] = None) -> str:
        """Recommend entry type based on analysis."""
        try:
            micro_conf = signal.get('micro_confirmation', 'N/A')
            path_clearance = signal.get('path_resistance', 0.7)
            
            # Prefer limit entries at POI with confirmation
            if micro_conf in ["Strong confirmation", "Moderate confirmation"]:
                if path_clearance >= 0.8:
                    return "Limit entry at POI (high conviction)"
                else:
                    return "Limit entry at POI (standard)"
            else:
                # Market entry only if very strong setup
                confluence_score = signal.get('confluence_score', 0.7)
                if confluence_score >= 0.85:
                    return "Market entry (strong setup)"
                else:
                    return "Wait for better confirmation"
                    
        except Exception as e:
            self.logger.error(f"Error recommending entry type: {e}")
            return "Standard limit entry"
    
    def _get_session_quality_for_symbol(self, symbol: str, hour: int) -> str:
        """Get session quality specific to symbol."""
        try:
            # London time based analysis
            if 'JPY' in symbol:
                # Asian session quality for JPY pairs
                if 22 <= hour or hour <= 2:
                    return "HIGH"
                elif 8 <= hour <= 16:
                    return "MEDIUM"
                else:
                    return "LOW"
            else:
                # Standard session quality
                if 8 <= hour <= 11:  # London morning
                    return "HIGH"
                elif 13 <= hour <= 16:  # London-NY overlap
                    return "HIGH"
                elif 15 <= hour <= 17:  # NY first 2 hours
                    return "MEDIUM"
                else:
                    return "LOW"
                    
        except Exception as e:
            logger.error(f"Error assessing liquidity: {e}")
            return "MEDIUM"
    
    def _load_data_with_validation(self, symbol: str, timeframe: str) -> Optional[pd.DataFrame]:
        """Load and validate market data."""
        try:
            if timeframe == '4h':
                data = load_ohlcv(symbol, interval='4h', lookback_days=30)
                if data is not None and len(data) > 150:
                    data = data.tail(150)  # Last 150 bars (~38 hours)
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
        """Score signals using ML model if available."""
        if not signals:
            return signals
        
        scored_signals = []
        
        for signal in signals:
            try:
                # Add basic confidence based on pattern strength
                base_confidence = signal.get('setup_strength', 0.5) * 100
                
                # Try to use ML model for additional scoring
                try:
                    # For now, use pattern-based scoring only
                    # TODO: Integrate with existing ML model if needed
                    confidence = base_confidence
                except Exception as e:
                    self.logger.debug(f"ML scoring failed for signal: {e}")
                    confidence = base_confidence
                
                # Ensure confidence is reasonable for scalping
                confidence = max(50, min(95, confidence))
                
                signal['confidence'] = confidence
                signal['raw_probability'] = confidence / 100
                signal['calibrated_probability'] = confidence / 100
                signal['binary_prediction'] = 1 if confidence >= 65 else 0
                signal['model_version'] = 'scalp-pattern-v1.0'
                
                # Add scalp-specific fields
                signal.setdefault('setup_type', signal.get('pattern', 'Unknown'))
                signal.setdefault('confluence_score', signal.get('setup_strength', 0.5))
                signal.setdefault('quality_score', confidence / 10)  # 5.0 to 9.5 range
                signal.setdefault('session', self._get_trading_session())
                signal.setdefault('market_structure', 'Scalp')
                
                # Calculate risk metrics
                self._add_risk_metrics(signal)
                
                scored_signals.append(signal)
                
            except Exception as e:
                self.logger.error(f"Error scoring signal: {e}")
                continue
        
        return scored_signals
    
    def _create_scalp_features(self, signal: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Create feature vector for ML scoring of scalp signals."""
        try:
            # Basic scalp features
            features = {
                'timeframe_1m': 1.0 if signal.get('timeframe') == '1m' else 0.0,
                'timeframe_5m': 1.0 if signal.get('timeframe') == '5m' else 0.0,
                'direction_long': 1.0 if signal.get('direction') == 'LONG' else 0.0,
                'direction_short': 1.0 if signal.get('direction') == 'SHORT' else 0.0,
                'risk_reward': signal.get('risk_reward', 2.0),
                'setup_strength': signal.get('setup_strength', 0.5),
            }
            
            # Pattern-based features
            pattern = signal.get('pattern', '')
            pattern_features = {
                'pattern_smc': 1.0 if any(p in pattern for p in ['liquidity', 'breaker', 'fvg']) else 0.0,
                'pattern_classic': 1.0 if any(p in pattern for p in ['flag', 'triangle', 'double']) else 0.0,
                'pattern_breakout': 1.0 if 'break' in pattern else 0.0,
            }
            features.update(pattern_features)
            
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
                    'risk_percentage': min(5.0, max(0.1, risk_pct)),
                    'reward_percentage': min(10.0, max(0.2, reward_pct)),
                })
            
            return features
            
        except Exception as e:
            self.logger.debug(f"Error creating scalp features: {e}")
            return None
    
    def _calculate_scalp_targets(self, signal: Dict[str, Any], data_1h: pd.DataFrame, data_15m: pd.DataFrame) -> Dict[str, Any]:
        """Calculate scalp-specific TP/SL for 2R-3R profits based on 1H context."""
        try:
            entry = signal.get('entry_price', 0)
            direction = signal.get('direction', 'LONG')
            symbol = signal.get('symbol', '')
            pattern_sl = signal.get('stop_loss', 0)
            pattern_tp = signal.get('take_profit', 0) 
            signal_strength = signal.get('setup_strength', 0.7)
            
            if entry <= 0:
                return signal
            
            # Calculate ATR for intelligent risk sizing
            atr_1h = self._calculate_atr(data_1h, period=14)
            atr_15m = self._calculate_atr(data_15m, period=14)
            
            # Calculate market structure levels (wider window for better structure)
            recent_highs = data_1h['high'].rolling(window=20).max().iloc[-1]
            recent_lows = data_1h['low'].rolling(window=20).min().iloc[-1]
            
            # Dynamic risk based on signal strength and market conditions
            # Strong signals (>0.8): Tighter stops, higher R:R
            # Medium signals (0.65-0.8): Balanced approach  
            # Weaker signals (<0.65): Wider stops for breathing room
            
            if signal_strength > 0.8:
                risk_multiplier = 0.3  # Tight stops for strong signals
                target_rr = 3.0       # Higher reward for strong setups
            elif signal_strength > 0.65:
                risk_multiplier = 0.5  # Balanced approach
                target_rr = 2.5       # Standard scalp target
            else:
                risk_multiplier = 0.7  # Wider stops for weaker signals
                target_rr = 2.0       # Minimum acceptable R:R
                
            # Check if pattern-provided SL/TP are intelligent
            pattern_has_good_rr = False
            if pattern_sl > 0 and pattern_tp > 0:
                if direction == 'LONG':
                    pattern_risk = entry - pattern_sl
                    pattern_reward = pattern_tp - entry
                else:
                    pattern_risk = pattern_sl - entry
                    pattern_reward = entry - pattern_tp
                    
                if pattern_risk > 0:
                    pattern_rr = pattern_reward / pattern_risk
                    # Accept pattern SL/TP if R:R >= 2.0 and reasonable risk size
                    max_acceptable_risk = (atr_1h * 0.8) if atr_1h > 0 else (atr_15m * 0.8)
                    if pattern_rr >= 2.0 and pattern_risk <= max_acceptable_risk:
                        pattern_has_good_rr = True
            
            if pattern_has_good_rr:
                # Use pattern-specific SL/TP (already intelligent)
                sl = pattern_sl
                tp = pattern_tp
                risk_amount = entry - sl if direction == 'LONG' else sl - entry
                actual_rr = pattern_rr
                self.logger.info(f"Using pattern-specific SL/TP for {symbol} - R:R {actual_rr:.2f}")
            else:
                # Calculate intelligent SL/TP based on market structure + signal strength
                base_risk = atr_1h * risk_multiplier if atr_1h > 0 else atr_15m * risk_multiplier
                
                if direction == 'LONG':
                    # Intelligent SL: Structure-based with signal strength adjustment
                    structure_sl = recent_lows * 0.9995  # Small buffer below structure
                    atr_sl = entry - base_risk
                    
                    # Choose most conservative (closest to entry) for strong signals
                    if signal_strength > 0.8:
                        sl = max(structure_sl, atr_sl)  # Tighter of the two
                    else:
                        sl = min(structure_sl, atr_sl)  # Wider of the two for breathing room
                        
                    risk_amount = entry - sl
                    
                    # Intelligent TP: Based on signal strength and structure
                    tp = entry + (risk_amount * target_rr)
                    
                    # Check for resistance levels and adjust TP if needed
                    if tp > recent_highs * 1.01:  # Don't target beyond major resistance
                        tp = recent_highs * 0.999
                        # Recalculate to ensure minimum 2:1 R:R
                        if (tp - entry) / risk_amount < 2.0:
                            tp = entry + (risk_amount * 2.0)
                    
                else:  # SHORT
                    # Intelligent SL: Structure-based with signal strength adjustment  
                    structure_sl = recent_highs * 1.0005  # Small buffer above structure
                    atr_sl = entry + base_risk
                    
                    # Choose most conservative (closest to entry) for strong signals
                    if signal_strength > 0.8:
                        sl = min(structure_sl, atr_sl)  # Tighter of the two
                    else:
                        sl = max(structure_sl, atr_sl)  # Wider of the two for breathing room
                        
                    risk_amount = sl - entry
                    
                    # Intelligent TP: Based on signal strength and structure
                    tp = entry - (risk_amount * target_rr)
                    
                    # Check for support levels and adjust TP if needed
                    if tp < recent_lows * 0.99:  # Don't target beyond major support
                        tp = recent_lows * 1.001
                        # Recalculate to ensure minimum 2:1 R:R
                        if (entry - tp) / risk_amount < 2.0:
                            tp = entry - (risk_amount * 2.0)
                
                actual_rr = (tp - entry) / risk_amount if direction == 'LONG' else (entry - tp) / risk_amount
                self.logger.info(f"Calculated intelligent SL/TP for {symbol} - R:R {actual_rr:.2f} (strength: {signal_strength:.1f})")
            
            # Calculate additional targets for partial exits
            if direction == 'LONG':
                tp_2r = entry + (risk_amount * 2.0)
                tp_3r = entry + (risk_amount * 3.0)
            else:
                tp_2r = entry - (risk_amount * 2.0) 
                tp_3r = entry - (risk_amount * 3.0)
            
            # Update signal with intelligent targets
            signal.update({
                'stop_loss': round(sl, 5),
                'take_profit': round(tp, 5),
                'take_profit_2r': round(tp_2r, 5),
                'take_profit_3r': round(tp_3r, 5),
                'risk_reward': round(actual_rr, 2),
                'risk_amount': round(risk_amount, 5),
                'signal_strength': signal_strength,
                'scalp_mode': True,
                'timeframe_context': '1H',
                'timeframe_execution': '15M',
                'sl_reasoning': f"Structure + ATR based (strength: {signal_strength:.1f})",
                'tp_reasoning': f"{actual_rr:.1f}R target with structure awareness"
            })
                
        except Exception as e:
            self.logger.debug(f"Error calculating scalp targets: {e}")
        
        return signal
    
    def _calculate_atr(self, data: pd.DataFrame, period: int = 14) -> float:
        """Calculate Average True Range."""
        try:
            high = data['high']
            low = data['low']
            close = data['close']
            
            tr1 = high - low
            tr2 = abs(high - close.shift())
            tr3 = abs(low - close.shift())
            
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(window=period).mean().iloc[-1]
            
            return atr if not pd.isna(atr) else 0.0
            
        except Exception as e:
            return 0.0

    def _add_risk_metrics(self, signal: Dict[str, Any]) -> None:
        """Add risk management metrics to signal."""
        try:
            entry = signal.get('entry_price', 0)
            sl = signal.get('stop_loss', 0) 
            tp = signal.get('take_profit', 0)
            direction = signal.get('direction', 'LONG')
            
            if entry > 0 and sl > 0 and tp > 0:
                # Calculate pip values (simplified)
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
                else:
                    sl_pips = (sl - entry) / pip_factor
                    tp_pips = (entry - tp) / pip_factor
                    risk_pct = (sl - entry) / entry * 100
                    reward_pct = (entry - tp) / entry * 100
                
                # Update signal with risk metrics
                signal.update({
                    'sl_pips': round(sl_pips, 1),
                    'tp_pips': round(tp_pips, 1),
                    'risk_percentage': round(risk_pct, 2),
                    'reward_percentage': round(reward_pct, 2),
                    'breakeven_win_rate': round(100 / (1 + signal.get('risk_reward', 2.0)), 1),
                })
                
                # Add scalp-specific reasoning
                pattern = signal.get('pattern', 'pattern')
                timeframe = signal.get('timeframe', '5m')
                existing_reason = signal.get('reasoning', '')
                
                signal['entry_reason'] = f"SCALP {pattern} setup on {timeframe}"
                signal['sl_reason'] = f"Structure-based SL: {sl_pips:.1f} pips"
                signal['tp_reason'] = f"Target: {tp_pips:.1f} pips ({signal.get('risk_reward', 2.0)}R)"
                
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
    
    def _enhance_scalp_signal(self, signal: Dict, data: pd.DataFrame) -> Dict:
        """Enhance ML signal with additional scalp-specific information."""
        try:
            current_bar = data.iloc[-1]
            
            # Add market context
            signal['current_price'] = current_bar['close']
            signal['volume'] = current_bar.get('volume', 0)
            
            # Session information
            current_hour = pd.to_datetime(current_bar.name).hour
            signal['session'] = self._get_session_by_hour(current_hour)
            signal['session_strength'] = self._get_session_strength(current_hour)
            
            # Market structure
            signal['trend_5m'] = self._get_short_term_trend(data, 5)
            signal['trend_12m'] = self._get_short_term_trend(data, 12)
            
            # Risk metrics
            signal['risk_pips'] = signal.get('sl_pips', 12)
            signal['reward_pips'] = signal.get('tp_pips', 18)
            signal['risk_reward_ratio'] = signal['reward_pips'] / signal['risk_pips']
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Error enhancing signal: {e}")
            return signal
    
    def _is_valid_scalp_signal(self, signal: Dict, data: pd.DataFrame) -> bool:
        """Validate scalp signal quality."""
        try:
            # Confidence check
            if signal.get('confidence', 0) < 60:
                return False
            
            # Risk-reward check
            if signal.get('risk_reward_ratio', 0) < 1.2:
                return False
            
            # Session check - only trade during active sessions
            session = signal.get('session', '')
            if session not in ['London', 'NY', 'Overlap']:
                return False
            
            # Volatility check - avoid low volatility periods
            if len(data) >= 50:
                current_vol = data['close'].rolling(12).std().iloc[-1]
                avg_vol = data['close'].rolling(50).std().mean()
                
                if current_vol < avg_vol * 0.5:  # Too quiet
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating signal: {e}")
            return False
    
    def _get_session_by_hour(self, hour: int) -> str:
        """Get current trading session by hour."""
        if 8 <= hour <= 16:
            return "London"
        elif 13 <= hour <= 21:
            return "NY"
        elif 13 <= hour <= 16:
            return "Overlap"
        else:
            return "Asian"
    
    def _get_session_strength(self, hour: int) -> str:
        """Get session strength for scalping."""
        if 13 <= hour <= 16:  # London-NY overlap
            return "HIGH"
        elif (9 <= hour <= 11) or (14 <= hour <= 17):  # Active periods
            return "MEDIUM"
        else:
            return "LOW"
    
    def _get_short_term_trend(self, data: pd.DataFrame, period: int) -> str:
        """Get short-term trend direction."""
        if len(data) < period:
            return "NEUTRAL"
        
        recent_data = data.tail(period)
        start_price = recent_data.iloc[0]['close']
        end_price = recent_data.iloc[-1]['close']
        
        change_pct = (end_price - start_price) / start_price * 100
        
        if change_pct > 0.05:
            return "BULLISH"
        elif change_pct < -0.05:
            return "BEARISH"
        else:
            return "NEUTRAL"