"""
Enhanced Scalp Quality Gates and Filtering System
Implements comprehensive quality gates for high-accuracy scalping signals.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import pytz
from dataclasses import dataclass

from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ScalpQualityMetrics:
    """Quality metrics for scalp signal evaluation."""
    session_score: float = 0.0
    spread_score: float = 0.0
    volatility_score: float = 0.0
    structure_strength: float = 0.0
    ob_quality: float = 0.0
    liquidity_logic: float = 0.0
    path_clearance: float = 0.0
    micro_confirmation: float = 0.0
    htf_alignment: float = 0.0
    overall_score: float = 0.0


class ScalpQualityGates:
    """Enhanced quality gates for scalping signal validation."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # Quality thresholds
        self.min_atr_multiplier = 0.8  # Minimum ATR relative to average
        self.max_spread_ratio = 0.3    # Max spread as % of SL
        self.min_displacement_pips = 8 # Minimum displacement strength
        self.min_confluence_score = 0.7 # Minimum confluence for entry
        
    def evaluate_signal_quality(self, signal: Dict, data_5m: pd.DataFrame, 
                               data_1m: Optional[pd.DataFrame] = None) -> Tuple[bool, ScalpQualityMetrics]:
        """
        Comprehensive quality evaluation for scalp signals.
        
        Args:
            signal: The scalp signal to evaluate
            data_5m: 5-minute OHLCV data
            data_1m: Optional 1-minute data for micro confirmation
            
        Returns:
            Tuple of (passes_quality_gates, quality_metrics)
        """
        metrics = ScalpQualityMetrics()
        
        try:
            symbol = signal.get('symbol', '')
            current_time = datetime.now(pytz.UTC)
            
            # 1. Session Quality Gate
            metrics.session_score = self._evaluate_session_quality(symbol, current_time)
            if metrics.session_score < 0.6:
                self.logger.debug(f"Session quality failed for {symbol}: {metrics.session_score:.2f}")
                return False, metrics
            
            # 2. Spread Quality Gate
            current_bar = data_5m.iloc[-1]
            metrics.spread_score = self._evaluate_spread_quality(signal, current_bar)
            if metrics.spread_score < 0.7:
                self.logger.debug(f"Spread quality failed for {symbol}: {metrics.spread_score:.2f}")
                return False, metrics
            
            # 3. Volatility Quality Gate
            metrics.volatility_score = self._evaluate_volatility_quality(data_5m)
            if metrics.volatility_score < 0.6:
                self.logger.debug(f"Volatility quality failed for {symbol}: {metrics.volatility_score:.2f}")
                return False, metrics
            
            # 4. Structure Strength Gate
            metrics.structure_strength = self._evaluate_structure_strength(signal, data_5m)
            if metrics.structure_strength < 0.7:
                self.logger.debug(f"Structure strength failed for {symbol}: {metrics.structure_strength:.2f}")
                return False, metrics
            
            # 5. Order Block Quality Gate
            metrics.ob_quality = self._evaluate_ob_quality(signal, data_5m)
            if metrics.ob_quality < 0.6:
                self.logger.debug(f"OB quality failed for {symbol}: {metrics.ob_quality:.2f}")
                return False, metrics
            
            # 6. Liquidity Logic Gate
            metrics.liquidity_logic = self._evaluate_liquidity_logic(signal, data_5m)
            if metrics.liquidity_logic < 0.6:
                self.logger.debug(f"Liquidity logic failed for {symbol}: {metrics.liquidity_logic:.2f}")
                return False, metrics
            
            # 7. Path to TP Clearance
            metrics.path_clearance = self._evaluate_path_clearance(signal, data_5m)
            if metrics.path_clearance < 0.7:
                self.logger.debug(f"Path clearance failed for {symbol}: {metrics.path_clearance:.2f}")
                return False, metrics
            
            # 8. Micro Confirmation (if 1m data available)
            if data_1m is not None:
                metrics.micro_confirmation = self._evaluate_micro_confirmation(signal, data_1m)
                if metrics.micro_confirmation < 0.6:
                    self.logger.debug(f"Micro confirmation failed for {symbol}: {metrics.micro_confirmation:.2f}")
                    return False, metrics
            else:
                metrics.micro_confirmation = 0.8  # Default when no 1m data
            
            # 9. HTF Alignment
            metrics.htf_alignment = self._evaluate_htf_alignment(signal, data_5m)
            
            # Calculate overall confluence score
            metrics.overall_score = self._calculate_confluence_score(metrics)
            
            # Final quality gate
            passes = metrics.overall_score >= self.min_confluence_score
            
            if passes:
                self.logger.info(f"✅ High-quality scalp signal for {symbol}: {metrics.overall_score:.2f}")
            else:
                self.logger.debug(f"❌ Signal quality below threshold for {symbol}: {metrics.overall_score:.2f}")
            
            return passes, metrics
            
        except Exception as e:
            self.logger.error(f"Error evaluating signal quality: {e}")
            return False, metrics
    
    def _evaluate_session_quality(self, symbol: str, current_time: datetime) -> float:
        """Evaluate trading session quality for scalping."""
        # Convert to London time for session analysis
        london_tz = pytz.timezone('Europe/London')
        london_time = current_time.astimezone(london_tz)
        hour = london_time.hour
        
        # High-quality sessions for scalping
        if 8 <= hour <= 11:  # London morning
            return 1.0
        elif 13 <= hour <= 15:  # London-NY overlap
            return 1.0
        elif 15 <= hour <= 17:  # First 2h of NY (London afternoon)
            return 0.9
        elif 'JPY' in symbol and (22 <= hour or hour <= 2):  # Asian session for JPY pairs
            return 0.8
        elif 9 <= hour <= 16:  # Extended London session
            return 0.7
        else:
            return 0.3  # Low-quality sessions
    
    def _evaluate_spread_quality(self, signal: Dict, current_bar: pd.Series) -> float:
        """Evaluate spread quality relative to intended SL."""
        try:
            symbol = signal.get('symbol', '')
            entry_price = signal.get('entry_price', current_bar['close'])
            stop_loss = signal.get('stop_loss', entry_price)
            
            # Estimate spread (use typical spreads for major pairs)
            spread_pips = self._estimate_spread_pips(symbol)
            sl_pips = abs(entry_price - stop_loss) / self._get_pip_value(symbol)
            
            if sl_pips <= 0:
                return 0.0
            
            spread_ratio = spread_pips / sl_pips
            
            # Quality scoring based on spread ratio
            if spread_ratio <= 0.1:  # Spread is 10% of SL or less
                return 1.0
            elif spread_ratio <= 0.2:  # 20% or less
                return 0.9
            elif spread_ratio <= 0.3:  # 30% or less
                return 0.7
            else:
                return 0.3  # Too large spread
                
        except Exception as e:
            self.logger.error(f"Error evaluating spread quality: {e}")
            return 0.5
    
    def _evaluate_volatility_quality(self, data: pd.DataFrame) -> float:
        """Evaluate volatility quality using ATR."""
        try:
            if len(data) < 20:
                return 0.5
            
            # Calculate ATR
            high = data['high']
            low = data['low']
            close = data['close']
            
            tr1 = high - low
            tr2 = np.abs(high - close.shift())
            tr3 = np.abs(low - close.shift())
            
            true_range = np.maximum(tr1, np.maximum(tr2, tr3))
            atr_14 = true_range.rolling(14).mean()
            
            current_atr = atr_14.iloc[-1]
            avg_atr = atr_14.rolling(50).mean().iloc[-1]
            
            if pd.isna(current_atr) or pd.isna(avg_atr) or avg_atr == 0:
                return 0.5
            
            atr_ratio = current_atr / avg_atr
            
            # Quality scoring based on ATR ratio
            if atr_ratio >= 1.2:  # High volatility
                return 1.0
            elif atr_ratio >= 1.0:  # Normal volatility
                return 0.9
            elif atr_ratio >= 0.8:  # Minimum acceptable
                return 0.7
            else:
                return 0.4  # Too low volatility
                
        except Exception as e:
            self.logger.error(f"Error evaluating volatility: {e}")
            return 0.5
    
    def _evaluate_structure_strength(self, signal: Dict, data: pd.DataFrame) -> float:
        """Evaluate BOS/CHoCH structure strength."""
        try:
            # Look for decisive breaks with strong displacement
            recent_bars = data.tail(10)
            
            if len(recent_bars) < 5:
                return 0.5
            
            # Calculate displacement strength
            displacement_pips = 0
            max_body_size = 0
            
            for i in range(len(recent_bars)):
                bar = recent_bars.iloc[i]
                body_size = abs(bar['close'] - bar['open'])
                range_size = bar['high'] - bar['low']
                
                max_body_size = max(max_body_size, body_size)
                
                # Convert to pips
                symbol = signal.get('symbol', '')
                pip_value = self._get_pip_value(symbol)
                displacement_pips = max(displacement_pips, range_size / pip_value)
            
            # Quality scoring
            if displacement_pips >= 15 and max_body_size > 0:
                return 1.0
            elif displacement_pips >= 10:
                return 0.8
            elif displacement_pips >= 8:
                return 0.7
            else:
                return 0.4
                
        except Exception as e:
            self.logger.error(f"Error evaluating structure strength: {e}")
            return 0.5
    
    def _evaluate_ob_quality(self, signal: Dict, data: pd.DataFrame) -> float:
        """Evaluate Order Block quality and freshness."""
        try:
            # Look for fresh, unmitigated order blocks
            recent_bars = data.tail(20)
            
            ob_score = 0.8  # Base score for detected OB
            
            # Check for OB characteristics in signal
            entry_price = signal.get('entry_price', 0)
            direction = signal.get('direction', 'LONG')
            
            if entry_price > 0:
                # Analyze recent price action around entry level
                price_touches = 0
                for _, bar in recent_bars.iterrows():
                    if direction == 'LONG':
                        if bar['low'] <= entry_price <= bar['high']:
                            price_touches += 1
                    else:
                        if bar['low'] <= entry_price <= bar['high']:
                            price_touches += 1
                
                # Fresh OB should have minimal touches
                if price_touches <= 1:
                    ob_score = 1.0  # Very fresh
                elif price_touches <= 2:
                    ob_score = 0.8  # Fresh
                elif price_touches <= 3:
                    ob_score = 0.6  # Acceptable
                else:
                    ob_score = 0.3  # Overused
            
            return ob_score
            
        except Exception as e:
            self.logger.error(f"Error evaluating OB quality: {e}")
            return 0.6
    
    def _evaluate_liquidity_logic(self, signal: Dict, data: pd.DataFrame) -> float:
        """Evaluate liquidity sweep → displacement → return logic."""
        try:
            recent_bars = data.tail(15)
            
            if len(recent_bars) < 10:
                return 0.5
            
            # Look for sweep pattern
            highs = recent_bars['high']
            lows = recent_bars['low']
            
            # Check for liquidity sweep (break of recent high/low then reversal)
            sweep_detected = False
            displacement_detected = False
            
            # Simple sweep detection
            recent_high = highs.rolling(5).max()
            recent_low = lows.rolling(5).min()
            
            for i in range(5, len(recent_bars)):
                current_bar = recent_bars.iloc[i]
                
                # Check for sweep of recent high (for shorts)
                if current_bar['high'] > recent_high.iloc[i-1]:
                    if i < len(recent_bars) - 2:  # Check for reversal
                        next_bars = recent_bars.iloc[i+1:]
                        if len(next_bars) > 0 and next_bars['close'].iloc[0] < current_bar['close']:
                            sweep_detected = True
                
                # Check for sweep of recent low (for longs)
                if current_bar['low'] < recent_low.iloc[i-1]:
                    if i < len(recent_bars) - 2:  # Check for reversal
                        next_bars = recent_bars.iloc[i+1:]
                        if len(next_bars) > 0 and next_bars['close'].iloc[0] > current_bar['close']:
                            sweep_detected = True
            
            # Check for displacement after sweep
            if sweep_detected:
                # Look for strong move after sweep
                displacement_detected = True  # Simplified for now
            
            # Scoring
            if sweep_detected and displacement_detected:
                return 1.0
            elif sweep_detected:
                return 0.8
            else:
                return 0.6
                
        except Exception as e:
            self.logger.error(f"Error evaluating liquidity logic: {e}")
            return 0.6
    
    def _evaluate_path_clearance(self, signal: Dict, data: pd.DataFrame) -> float:
        """Evaluate path to TP clearance."""
        try:
            entry_price = signal.get('entry_price', 0)
            take_profit = signal.get('take_profit', 0)
            direction = signal.get('direction', 'LONG')
            
            if entry_price == 0 or take_profit == 0:
                return 0.7
            
            recent_bars = data.tail(20)
            
            # Check for opposing structure in the path
            obstacles = 0
            
            if direction == 'LONG':
                # Check for resistance levels between entry and TP
                for _, bar in recent_bars.iterrows():
                    high = bar['high']
                    if entry_price < high < take_profit:
                        # Check if this level was significant
                        touches = sum(1 for _, b in recent_bars.iterrows() 
                                    if abs(b['high'] - high) / high < 0.001)  # 0.1% tolerance
                        if touches >= 2:
                            obstacles += 1
            else:
                # Check for support levels between entry and TP
                for _, bar in recent_bars.iterrows():
                    low = bar['low']
                    if take_profit < low < entry_price:
                        touches = sum(1 for _, b in recent_bars.iterrows() 
                                    if abs(b['low'] - low) / low < 0.001)
                        if touches >= 2:
                            obstacles += 1
            
            # Scoring based on obstacles
            if obstacles == 0:
                return 1.0
            elif obstacles == 1:
                return 0.8
            elif obstacles == 2:
                return 0.6
            else:
                return 0.4
                
        except Exception as e:
            self.logger.error(f"Error evaluating path clearance: {e}")
            return 0.7
    
    def _evaluate_micro_confirmation(self, signal: Dict, data_1m: pd.DataFrame) -> float:
        """Evaluate micro confirmation on 1m timeframe."""
        try:
            if len(data_1m) < 10:
                return 0.7  # Default when insufficient data
            
            recent_1m = data_1m.tail(10)
            
            # Look for small BOS or rejection at POI
            direction = signal.get('direction', 'LONG')
            entry_price = signal.get('entry_price', 0)
            
            confirmation_score = 0.6  # Base score
            
            # Check for price action confirmation
            for i in range(len(recent_1m) - 2, len(recent_1m)):
                if i < 0:
                    continue
                    
                bar = recent_1m.iloc[i]
                
                if direction == 'LONG':
                    # Look for rejection/hammer at POI
                    if bar['close'] > bar['open']:  # Bullish bar
                        lower_shadow = bar['open'] - bar['low']
                        body = bar['close'] - bar['open']
                        if lower_shadow > body * 1.5:  # Strong rejection
                            confirmation_score = 1.0
                else:
                    # Look for bearish rejection at POI
                    if bar['close'] < bar['open']:  # Bearish bar
                        upper_shadow = bar['high'] - bar['open']
                        body = bar['open'] - bar['close']
                        if upper_shadow > body * 1.5:  # Strong rejection
                            confirmation_score = 1.0
            
            return confirmation_score
            
        except Exception as e:
            self.logger.error(f"Error evaluating micro confirmation: {e}")
            return 0.7
    
    def _evaluate_htf_alignment(self, signal: Dict, data: pd.DataFrame) -> float:
        """Evaluate higher timeframe alignment."""
        try:
            # Simple HTF alignment using longer-term moving averages
            if len(data) < 50:
                return 0.7
            
            close = data['close']
            direction = signal.get('direction', 'LONG')
            
            # Calculate longer-term trend
            sma_20 = close.rolling(20).mean()
            sma_50 = close.rolling(50).mean()
            
            current_price = close.iloc[-1]
            sma_20_val = sma_20.iloc[-1]
            sma_50_val = sma_50.iloc[-1]
            
            if pd.isna(sma_20_val) or pd.isna(sma_50_val):
                return 0.7
            
            if direction == 'LONG':
                # For longs, prefer price above MAs and MAs ascending
                if current_price > sma_20_val > sma_50_val:
                    return 1.0
                elif current_price > sma_20_val:
                    return 0.8
                else:
                    return 0.6
            else:
                # For shorts, prefer price below MAs and MAs descending
                if current_price < sma_20_val < sma_50_val:
                    return 1.0
                elif current_price < sma_20_val:
                    return 0.8
                else:
                    return 0.6
                    
        except Exception as e:
            self.logger.error(f"Error evaluating HTF alignment: {e}")
            return 0.7
    
    def _calculate_confluence_score(self, metrics: ScalpQualityMetrics) -> float:
        """Calculate overall confluence score from individual metrics."""
        # Weighted scoring for different factors
        weights = {
            'session': 0.15,
            'spread': 0.10,
            'volatility': 0.10,
            'structure': 0.20,
            'ob_quality': 0.15,
            'liquidity': 0.15,
            'path': 0.10,
            'micro': 0.05,
            'htf': 0.10
        }
        
        score = (
            weights['session'] * metrics.session_score +
            weights['spread'] * metrics.spread_score +
            weights['volatility'] * metrics.volatility_score +
            weights['structure'] * metrics.structure_strength +
            weights['ob_quality'] * metrics.ob_quality +
            weights['liquidity'] * metrics.liquidity_logic +
            weights['path'] * metrics.path_clearance +
            weights['micro'] * metrics.micro_confirmation +
            weights['htf'] * metrics.htf_alignment
        )
        
        return min(1.0, max(0.0, score))
    
    def _estimate_spread_pips(self, symbol: str) -> float:
        """Estimate typical spread in pips for symbol."""
        spreads = {
            'EURUSD=X': 0.5,
            'GBPUSD=X': 0.8,
            'USDJPY=X': 0.7,
            'USDCHF=X': 1.0,
            'AUDUSD=X': 0.8,
            'USDCAD=X': 1.2,
            'NZDUSD=X': 1.5,
            'EURJPY=X': 1.0,
            'GBPJPY=X': 1.5,
            'AUDJPY=X': 1.2
        }
        return spreads.get(symbol, 1.5)  # Default spread
    
    def _get_pip_value(self, symbol: str) -> float:
        """Get pip value for symbol."""
        if 'JPY' in symbol:
            return 0.01
        else:
            return 0.0001


class ScalpSignalSuppressor:
    """Handles signal suppression to avoid crowding."""
    
    def __init__(self):
        self.recent_signals: Dict[str, List[Dict]] = {}
        self.suppression_window = timedelta(minutes=15)  # 15-minute suppression window
    
    def should_suppress_signal(self, signal: Dict) -> bool:
        """Check if signal should be suppressed due to recent similar signals."""
        symbol = signal.get('symbol', '')
        current_time = datetime.now()
        
        # Clean old signals
        self._clean_old_signals(symbol, current_time)
        
        # Check for recent signals
        if symbol in self.recent_signals:
            for recent_signal in self.recent_signals[symbol]:
                recent_confidence = recent_signal.get('confidence', 0)
                current_confidence = signal.get('confidence', 0)
                
                # Keep only the highest confidence signal in the window
                if recent_confidence >= current_confidence:
                    return True  # Suppress lower confidence signal
                else:
                    # Remove lower confidence signal
                    self.recent_signals[symbol].remove(recent_signal)
        
        # Add current signal to tracking
        if symbol not in self.recent_signals:
            self.recent_signals[symbol] = []
        
        signal_copy = signal.copy()
        signal_copy['timestamp'] = current_time
        self.recent_signals[symbol].append(signal_copy)
        
        return False
    
    def _clean_old_signals(self, symbol: str, current_time: datetime):
        """Remove signals outside the suppression window."""
        if symbol in self.recent_signals:
            self.recent_signals[symbol] = [
                s for s in self.recent_signals[symbol]
                if current_time - s.get('timestamp', current_time) < self.suppression_window
            ]