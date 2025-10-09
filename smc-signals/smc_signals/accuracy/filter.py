#!/usr/bin/env python3
"""
Advanced Signal Filter System
Multi-layered filtering approach to eliminate low-probability signals
and enhance overall system accuracy.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pytz

class SignalFilter:
    """Advanced signal filtering system with multiple quality gates."""
    
    def __init__(self):
        self.filter_stages = [
            'basic_validation',
            'technical_quality',
            'market_structure',
            'risk_management',
            'timing_optimization',
            'confluence_validation'
        ]
        
        # Minimum thresholds for each signal type
        self.thresholds = {
            'DAY': {
                'min_confidence': 70.0,
                'min_risk_reward': 1.5,
                'max_risk_percentage': 3.0,
                'min_confluence_factors': 2,
                'required_trend_alignment': 0.6
            },
            'SCALP': {
                'min_confidence': 65.0,
                'min_risk_reward': 1.2,
                'max_risk_percentage': 2.0,
                'min_confluence_factors': 1,
                'required_trend_alignment': 0.5
            }
        }
    
    def filter_signals(self, signals: List[Dict[str, Any]], signal_type: str = 'DAY') -> List[Dict[str, Any]]:
        """
        Apply comprehensive filtering to signals.
        
        Args:
            signals: Raw signals to filter
            signal_type: 'DAY' or 'SCALP'
            
        Returns:
            Filtered high-quality signals
        """
        if not signals:
            return []
        
        filtered_signals = signals.copy()
        filter_stats = {}
        
        # Stage 1: Basic Validation
        filtered_signals, stats = self._filter_basic_validation(filtered_signals, signal_type)
        filter_stats['basic_validation'] = stats
        
        # Stage 2: Technical Quality
        filtered_signals, stats = self._filter_technical_quality(filtered_signals, signal_type)
        filter_stats['technical_quality'] = stats
        
        # Stage 3: Market Structure
        filtered_signals, stats = self._filter_market_structure(filtered_signals, signal_type)
        filter_stats['market_structure'] = stats
        
        # Stage 4: Risk Management
        filtered_signals, stats = self._filter_risk_management(filtered_signals, signal_type)
        filter_stats['risk_management'] = stats
        
        # Stage 5: Timing Optimization
        filtered_signals, stats = self._filter_timing_optimization(filtered_signals, signal_type)
        filter_stats['timing_optimization'] = stats
        
        # Stage 6: Confluence Validation
        filtered_signals, stats = self._filter_confluence_validation(filtered_signals, signal_type)
        filter_stats['confluence_validation'] = stats
        
        # Add filter statistics to each signal
        for signal in filtered_signals:
            signal['filter_stats'] = filter_stats
            signal['filter_quality'] = self._calculate_filter_quality(signal, signal_type)
        
        # Final ranking by quality
        filtered_signals.sort(key=lambda x: x.get('filter_quality', 0), reverse=True)
        
        return filtered_signals
    
    def _filter_basic_validation(self, signals: List[Dict[str, Any]], signal_type: str) -> tuple:
        """Stage 1: Basic validation filter."""
        valid_signals = []
        thresholds = self.thresholds[signal_type]
        
        for signal in signals:
            # Check required fields
            required_fields = ['symbol', 'direction', 'entry_price', 'stop_loss', 'take_profit', 'confidence']
            if not all(field in signal and signal[field] is not None for field in required_fields):
                continue
            
            # Check confidence threshold
            if signal.get('confidence', 0) < thresholds['min_confidence']:
                continue
            
            # Check basic price validation
            entry = signal.get('entry_price', 0)
            sl = signal.get('stop_loss', 0)
            tp = signal.get('take_profit', 0)
            
            if entry <= 0 or sl <= 0 or tp <= 0:
                continue
            
            # Check logical price relationships
            direction = signal.get('direction', 'LONG')
            if direction == 'LONG':
                if sl >= entry or tp <= entry:
                    continue
            else:  # SHORT
                if sl <= entry or tp >= entry:
                    continue
            
            valid_signals.append(signal)
        
        stats = {
            'input_count': len(signals),
            'output_count': len(valid_signals),
            'rejection_rate': (len(signals) - len(valid_signals)) / len(signals) if signals else 0
        }
        
        return valid_signals, stats
    
    def _filter_technical_quality(self, signals: List[Dict[str, Any]], signal_type: str) -> tuple:
        """Stage 2: Technical quality filter."""
        quality_signals = []
        thresholds = self.thresholds[signal_type]
        
        for signal in signals:
            # Risk-reward validation
            rr_ratio = signal.get('risk_reward', 0)
            if rr_ratio < thresholds['min_risk_reward']:
                continue
            
            # Risk percentage validation
            risk_pct = signal.get('risk_percentage', 0)
            if risk_pct > thresholds['max_risk_percentage']:
                continue
            
            # Pattern quality check
            pattern = signal.get('pattern', '')
            if not pattern or pattern.lower() in ['unknown', 'none']:
                continue
            
            # Trend alignment check (if enhanced analysis available)
            if 'accuracy_factors' in signal:
                trend_alignment = signal['accuracy_factors'].get('trend_alignment', 0)
                if trend_alignment < thresholds['required_trend_alignment']:
                    continue
            
            quality_signals.append(signal)
        
        stats = {
            'input_count': len(signals),
            'output_count': len(quality_signals),
            'rejection_rate': (len(signals) - len(quality_signals)) / len(signals) if signals else 0
        }
        
        return quality_signals, stats
    
    def _filter_market_structure(self, signals: List[Dict[str, Any]], signal_type: str) -> tuple:
        """Stage 3: Market structure filter."""
        structure_signals = []
        
        for signal in signals:
            # Check for market structure alignment
            market_structure = signal.get('market_structure', '')
            if not market_structure:
                continue
            
            # Session validation
            session = signal.get('session', '')
            if signal_type == 'DAY' and session not in ['LONDON', 'NY', 'ASIA']:
                continue
            
            # Volatility regime check (if available)
            if 'accuracy_factors' in signal:
                vol_regime = signal['accuracy_factors'].get('volatility_regime', 0)
                if vol_regime < 0.4:  # Too low or too high volatility
                    continue
            
            structure_signals.append(signal)
        
        stats = {
            'input_count': len(signals),
            'output_count': len(structure_signals),
            'rejection_rate': (len(signals) - len(structure_signals)) / len(signals) if signals else 0
        }
        
        return structure_signals, stats
    
    def _filter_risk_management(self, signals: List[Dict[str, Any]], signal_type: str) -> tuple:
        """Stage 4: Risk management filter."""
        risk_signals = []
        
        for signal in signals:
            # Check pip values are reasonable
            sl_pips = signal.get('sl_pips', 0)
            tp_pips = signal.get('tp_pips', 0)
            
            # Reasonable pip ranges by signal type (updated for increased SL breathing room)
            if signal_type == 'DAY':
                if sl_pips < 25 or sl_pips > 200:  # 25-200 pips for DAY (increased minimum from 10)
                    continue
                if tp_pips < 50 or tp_pips > 400:  # 50-400 pips for DAY (increased minimum from 15)
                    continue
            else:  # SCALP
                if sl_pips < 15 or sl_pips > 80:   # 15-80 pips for SCALP (increased from 5-50)
                    continue
                if tp_pips < 25 or tp_pips > 150:  # 25-150 pips for SCALP (increased from 8-100)
                    continue
            
            # Breakeven win rate check
            breakeven_wr = signal.get('breakeven_win_rate', 0)
            if breakeven_wr > 70:  # Unrealistic win rate requirement
                continue
            
            risk_signals.append(signal)
        
        stats = {
            'input_count': len(signals),
            'output_count': len(risk_signals),
            'rejection_rate': (len(signals) - len(risk_signals)) / len(signals) if signals else 0
        }
        
        return risk_signals, stats
    
    def _filter_timing_optimization(self, signals: List[Dict[str, Any]], signal_type: str) -> tuple:
        """Stage 5: Timing optimization filter."""
        timing_signals = []
        
        singapore_tz = pytz.timezone('Asia/Singapore')
        now = datetime.now(singapore_tz)
        current_hour = now.hour
        
        for signal in signals:
            # Session timing validation
            if 'accuracy_factors' in signal:
                session_timing = signal['accuracy_factors'].get('session_timing', 0)
                if session_timing < 0.5:  # Poor timing
                    continue
            
            # Avoid signals during low-liquidity periods
            if signal_type == 'DAY':
                # Avoid 22:00-01:00 SGT (low liquidity gap)
                if 22 <= current_hour or current_hour <= 1:
                    continue
            
            # Check signal validity period
            valid_until = signal.get('valid_until')
            if valid_until:
                if isinstance(valid_until, str):
                    valid_until = datetime.fromisoformat(valid_until.replace('Z', '+00:00'))
                
                if valid_until.replace(tzinfo=None) <= now.replace(tzinfo=None):
                    continue  # Signal expired
            
            timing_signals.append(signal)
        
        stats = {
            'input_count': len(signals),
            'output_count': len(timing_signals),
            'rejection_rate': (len(signals) - len(timing_signals)) / len(signals) if signals else 0
        }
        
        return timing_signals, stats
    
    def _filter_confluence_validation(self, signals: List[Dict[str, Any]], signal_type: str) -> tuple:
        """Stage 6: Confluence validation filter."""
        confluence_signals = []
        thresholds = self.thresholds[signal_type]
        
        for signal in signals:
            # Check confluence factors count
            confluence_factors = signal.get('confluence_factors', [])
            if len(confluence_factors) < thresholds['min_confluence_factors']:
                continue
            
            # Check confluence strength (if available)
            if 'accuracy_factors' in signal:
                confluence_strength = signal['accuracy_factors'].get('confluence_strength', 0)
                if confluence_strength < 0.5:
                    continue
            
            # Validate confluence quality
            high_quality_factors = ['trendline', 'support_resistance', 'fibonacci', 'volume', 'smc']
            quality_count = sum(1 for factor in confluence_factors if any(hq in factor.lower() for hq in high_quality_factors))
            
            if quality_count == 0:  # At least one high-quality factor required
                continue
            
            confluence_signals.append(signal)
        
        stats = {
            'input_count': len(signals),
            'output_count': len(confluence_signals),
            'rejection_rate': (len(signals) - len(confluence_signals)) / len(signals) if signals else 0
        }
        
        return confluence_signals, stats
    
    def _calculate_filter_quality(self, signal: Dict[str, Any], signal_type: str) -> float:
        """Calculate overall filter quality score."""
        quality_score = 0.0
        
        # Base confidence score (40% weight)
        confidence = signal.get('confidence', 0)
        quality_score += (confidence / 100) * 0.4
        
        # Risk-reward score (20% weight)
        rr_ratio = signal.get('risk_reward', 0)
        rr_score = min(1.0, rr_ratio / 3.0)  # Max at 3:1
        quality_score += rr_score * 0.2
        
        # Confluence score (20% weight)
        confluence_factors = len(signal.get('confluence_factors', []))
        confluence_score = min(1.0, confluence_factors / 4.0)  # Max at 4+ factors
        quality_score += confluence_score * 0.2
        
        # Enhanced analysis score (20% weight)
        if 'accuracy_factors' in signal:
            enhanced_score = np.mean(list(signal['accuracy_factors'].values()))
            quality_score += enhanced_score * 0.2
        else:
            quality_score += 0.5 * 0.2  # Neutral if not available
        
        return quality_score * 100  # Convert to percentage
    
    def get_filter_summary(self, original_count: int, filtered_count: int, 
                          filter_stats: Dict[str, Any]) -> str:
        """Generate a summary of filtering results."""
        summary_parts = [
            f"Signal Filtering Summary:",
            f"  Original signals: {original_count}",
            f"  Final signals: {filtered_count}",
            f"  Overall retention: {filtered_count/original_count*100:.1f}%" if original_count > 0 else "  Overall retention: 0.0%"
        ]
        
        for stage, stats in filter_stats.items():
            retention = (1 - stats['rejection_rate']) * 100
            summary_parts.append(f"  {stage}: {retention:.1f}% retained")
        
        return "\n".join(summary_parts)