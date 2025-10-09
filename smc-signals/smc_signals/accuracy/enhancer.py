#!/usr/bin/env python3
"""
Signal Accuracy Enhancement Framework
Comprehensive solution to improve trading signal accuracy through:
1. Advanced confluence detection
2. Market structure analysis
3. Enhanced pattern validation
4. Dynamic confidence scoring
5. Risk-adjusted filtering
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import pytz

class AccuracyEnhancer:
    """Advanced signal accuracy enhancement engine."""
    
    def __init__(self):
        self.accuracy_factors = {
            'trend_alignment': 0.25,      # 25% weight - trend direction consistency
            'confluence_strength': 0.20,   # 20% weight - multiple factor confluence
            'volatility_regime': 0.15,     # 15% weight - market volatility context
            'support_resistance': 0.15,    # 15% weight - key level proximity
            'volume_confirmation': 0.10,   # 10% weight - volume backing
            'session_timing': 0.10,       # 10% weight - optimal trading hours
            'risk_reward_quality': 0.05   # 5% weight - R:R optimization
        }
    
    def enhance_signal_accuracy(self, signal: Dict[str, Any], data_4h: pd.DataFrame, 
                              data_1h: pd.DataFrame) -> Dict[str, Any]:
        """
        Enhance signal accuracy through comprehensive analysis.
        
        Returns enhanced signal with improved confidence score.
        """
        # Calculate individual accuracy factors
        factors = {}
        
        # 1. Trend Alignment Analysis (25% weight)
        factors['trend_alignment'] = self._analyze_trend_alignment(signal, data_4h, data_1h)
        
        # 2. Confluence Strength (20% weight)
        factors['confluence_strength'] = self._analyze_confluence_strength(signal, data_4h, data_1h)
        
        # 3. Volatility Regime (15% weight)
        factors['volatility_regime'] = self._analyze_volatility_regime(signal, data_4h, data_1h)
        
        # 4. Support/Resistance Quality (15% weight)
        factors['support_resistance'] = self._analyze_support_resistance(signal, data_4h, data_1h)
        
        # 5. Volume Confirmation (10% weight)
        factors['volume_confirmation'] = self._analyze_volume_confirmation(signal, data_1h)
        
        # 6. Session Timing (10% weight)
        factors['session_timing'] = self._analyze_session_timing(signal)
        
        # 7. Risk-Reward Quality (5% weight)
        factors['risk_reward_quality'] = self._analyze_risk_reward_quality(signal)
        
        # Calculate enhanced confidence
        enhanced_confidence = self._calculate_enhanced_confidence(factors)
        
        # Update signal with enhanced metrics
        signal.update({
            'enhanced_confidence': enhanced_confidence,
            'accuracy_factors': factors,
            'confidence_boost': enhanced_confidence - signal.get('confidence', 70),
            'quality_grade': self._get_quality_grade(enhanced_confidence),
            'accuracy_analysis': self._generate_accuracy_analysis(factors)
        })
        
        # Update the main confidence score
        signal['confidence'] = enhanced_confidence
        
        return signal
    
    def _analyze_trend_alignment(self, signal: Dict[str, Any], data_4h: pd.DataFrame, 
                               data_1h: pd.DataFrame) -> float:
        """Analyze multi-timeframe trend alignment (25% weight)."""
        try:
            direction = signal.get('direction', 'LONG')
            
            # 4H trend analysis
            trend_4h = self._get_trend_direction(data_4h, 'sma_20')
            trend_4h_long = self._get_trend_direction(data_4h, 'sma_50')
            
            # 1H trend analysis
            trend_1h = self._get_trend_direction(data_1h, 'sma_20')
            
            # Trend alignment scoring
            alignment_score = 0.0
            
            # Perfect alignment (all timeframes agree): +100%
            if direction == 'LONG':
                if trend_4h > 0 and trend_4h_long > 0 and trend_1h > 0:
                    alignment_score = 1.0
                elif trend_4h > 0 and trend_1h > 0:
                    alignment_score = 0.8
                elif trend_4h > 0 or trend_1h > 0:
                    alignment_score = 0.6
                else:
                    alignment_score = 0.3  # Counter-trend
            else:  # SHORT
                if trend_4h < 0 and trend_4h_long < 0 and trend_1h < 0:
                    alignment_score = 1.0
                elif trend_4h < 0 and trend_1h < 0:
                    alignment_score = 0.8
                elif trend_4h < 0 or trend_1h < 0:
                    alignment_score = 0.6
                else:
                    alignment_score = 0.3  # Counter-trend
            
            return alignment_score
            
        except Exception:
            return 0.5  # Neutral if analysis fails
    
    def _analyze_confluence_strength(self, signal: Dict[str, Any], data_4h: pd.DataFrame, 
                                   data_1h: pd.DataFrame) -> float:
        """Analyze confluence factor strength (20% weight)."""
        try:
            confluence_factors = signal.get('confluence_factors', [])
            pattern_type = signal.get('pattern', '')
            
            # Base confluence from number of factors
            factor_count = len(confluence_factors)
            base_score = min(1.0, factor_count / 4.0)  # Max at 4+ factors
            
            # Quality bonus for high-value confluence
            quality_bonus = 0.0
            high_value_factors = ['trendline', 'support_resistance', 'fibonacci', 'volume']
            for factor in confluence_factors:
                if any(hv in factor.lower() for hv in high_value_factors):
                    quality_bonus += 0.15
            
            # Pattern quality bonus
            pattern_bonus = 0.0
            strong_patterns = ['double_top', 'double_bottom', 'head_shoulders', 'triangle']
            if any(pattern in pattern_type.lower() for pattern in strong_patterns):
                pattern_bonus = 0.2
            
            total_score = min(1.0, base_score + quality_bonus + pattern_bonus)
            return total_score
            
        except Exception:
            return 0.5
    
    def _analyze_volatility_regime(self, signal: Dict[str, Any], data_4h: pd.DataFrame, 
                                 data_1h: pd.DataFrame) -> float:
        """Analyze current volatility regime (15% weight)."""
        try:
            # Calculate ATR-based volatility
            if 'atr' not in data_1h.columns:
                data_1h['atr'] = self._calculate_atr(data_1h)
            
            current_atr = data_1h['atr'].iloc[-1]
            avg_atr = data_1h['atr'].tail(20).mean()
            
            # Volatility ratio
            vol_ratio = current_atr / avg_atr if avg_atr > 0 else 1.0
            
            # Optimal volatility range (1.2-2.0x average)
            if 1.2 <= vol_ratio <= 2.0:
                vol_score = 1.0  # Ideal volatility
            elif 1.0 <= vol_ratio < 1.2:
                vol_score = 0.7  # Low volatility
            elif 2.0 < vol_ratio <= 3.0:
                vol_score = 0.6  # High volatility
            else:
                vol_score = 0.3  # Extreme volatility
            
            return vol_score
            
        except Exception:
            return 0.5
    
    def _analyze_support_resistance(self, signal: Dict[str, Any], data_4h: pd.DataFrame, 
                                  data_1h: pd.DataFrame) -> float:
        """Analyze support/resistance level quality (15% weight)."""
        try:
            entry_price = signal.get('entry_price', 0)
            if entry_price <= 0:
                return 0.5
            
            # Find nearest support/resistance levels
            highs = data_4h['high'].values
            lows = data_4h['low'].values
            
            # Calculate distance to nearest significant level
            all_levels = np.concatenate([highs, lows])
            distances = np.abs(all_levels - entry_price) / entry_price
            nearest_distance = np.min(distances[distances > 0])
            
            # Score based on proximity to key levels
            if nearest_distance < 0.002:  # Very close (0.2%)
                return 1.0
            elif nearest_distance < 0.005:  # Close (0.5%)
                return 0.8
            elif nearest_distance < 0.01:  # Moderate (1.0%)
                return 0.6
            else:
                return 0.4
                
        except Exception:
            return 0.5
    
    def _analyze_volume_confirmation(self, signal: Dict[str, Any], data_1h: pd.DataFrame) -> float:
        """Analyze volume confirmation (10% weight)."""
        try:
            if 'volume' not in data_1h.columns:
                return 0.5
            
            recent_volume = data_1h['volume'].tail(3).mean()
            avg_volume = data_1h['volume'].tail(20).mean()
            
            volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1.0
            
            # Volume confirmation scoring
            if volume_ratio >= 1.5:
                return 1.0  # Strong volume
            elif volume_ratio >= 1.2:
                return 0.8  # Good volume
            elif volume_ratio >= 0.8:
                return 0.6  # Average volume
            else:
                return 0.3  # Weak volume
                
        except Exception:
            return 0.5
    
    def _analyze_session_timing(self, signal: Dict[str, Any]) -> float:
        """Analyze session timing quality (10% weight)."""
        try:
            singapore_tz = pytz.timezone('Asia/Singapore')
            now = datetime.now(singapore_tz)
            hour = now.hour
            
            # High-activity session scoring
            if 8 <= hour <= 11:  # London open
                return 1.0
            elif 16 <= hour <= 19:  # NY open
                return 1.0
            elif 12 <= hour <= 15:  # London afternoon
                return 0.8
            elif 20 <= hour <= 22:  # NY afternoon
                return 0.8
            elif 1 <= hour <= 4:  # Asia active
                return 0.6
            else:  # Low activity
                return 0.4
                
        except Exception:
            return 0.5
    
    def _analyze_risk_reward_quality(self, signal: Dict[str, Any]) -> float:
        """Analyze risk-reward ratio quality (5% weight)."""
        try:
            rr_ratio = signal.get('risk_reward', 0)
            
            # Optimal R:R scoring
            if rr_ratio >= 3.0:
                return 1.0  # Excellent R:R
            elif rr_ratio >= 2.0:
                return 0.9  # Good R:R
            elif rr_ratio >= 1.5:
                return 0.7  # Acceptable R:R
            elif rr_ratio >= 1.0:
                return 0.5  # Marginal R:R
            else:
                return 0.2  # Poor R:R
                
        except Exception:
            return 0.5
    
    def _calculate_enhanced_confidence(self, factors: Dict[str, float]) -> float:
        """Calculate enhanced confidence score using weighted factors."""
        total_score = 0.0
        
        for factor_name, weight in self.accuracy_factors.items():
            factor_score = factors.get(factor_name, 0.5)
            total_score += factor_score * weight
        
        # Convert to percentage and ensure reasonable range
        enhanced_confidence = total_score * 100
        return max(40, min(95, enhanced_confidence))
    
    def _get_quality_grade(self, confidence: float) -> str:
        """Get quality grade based on confidence."""
        if confidence >= 85:
            return 'A+'
        elif confidence >= 80:
            return 'A'
        elif confidence >= 75:
            return 'B+'
        elif confidence >= 70:
            return 'B'
        elif confidence >= 65:
            return 'C+'
        elif confidence >= 60:
            return 'C'
        else:
            return 'D'
    
    def _generate_accuracy_analysis(self, factors: Dict[str, float]) -> str:
        """Generate human-readable accuracy analysis."""
        analysis_parts = []
        
        for factor_name, score in factors.items():
            if score >= 0.8:
                analysis_parts.append(f"{factor_name}: Excellent ({score:.1%})")
            elif score >= 0.6:
                analysis_parts.append(f"{factor_name}: Good ({score:.1%})")
            elif score >= 0.4:
                analysis_parts.append(f"{factor_name}: Fair ({score:.1%})")
            else:
                analysis_parts.append(f"{factor_name}: Weak ({score:.1%})")
        
        return "; ".join(analysis_parts)
    
    def _get_trend_direction(self, data: pd.DataFrame, ma_column: str) -> float:
        """Get trend direction from moving average."""
        try:
            if ma_column not in data.columns:
                return 0.0
            
            ma_values = data[ma_column].tail(10)
            current_ma = ma_values.iloc[-1]
            prev_ma = ma_values.iloc[-5]
            
            return (current_ma - prev_ma) / prev_ma if prev_ma > 0 else 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_atr(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range."""
        high = data['high']
        low = data['low']
        close = data['close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(period).mean()