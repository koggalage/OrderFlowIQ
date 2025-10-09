"""
SCALP Pattern Detection
Detects micro-setups and price-action patterns for fast scalping.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pytz

class ScalpPatternDetector:
    """Detects scalping patterns on 1m/5m timeframes."""
    
    def __init__(self):
        self.patterns = [
            'liquidity_sweep_bos',
            'breaker',
            'fvg_tap',
            'flag',
            'pennant',
            'triangle_symmetrical',
            'triangle_ascending',
            'triangle_descending',
            'wedge_rising',
            'wedge_falling',
            'rectangle_break',
            'cup_handle',
            'rounded_bottom',
            'three_drives',
            'three_valleys',
            'three_peaks',
            'double_top',
            'double_bottom',
            'head_shoulders',
            'inv_head_shoulders',
            'diamond_top',
            'diamond_bottom',
            'expanding_triangle',
            'trendline_break',
            'session_break',
            'round_number_bounce',
            'inside_bar_break',
            'nr4_break',
            'nr7_break',
            'micro_double_top',
            'micro_double_bottom',
            'micro_head_shoulders'
        ]
        self.setup_counter = 1000  # Start from 1000 to avoid conflicts with SWING signals
        self.context = {}  # Store 1H context for 15min analysis
    
    def _get_next_setup_index(self) -> int:
        """Get next setup index for SCALP signals."""
        self.setup_counter += 1
        return self.setup_counter
    
    def _create_signal_dict(self, symbol: str, timeframe: str, direction: str, 
                           entry: float, stop_loss: float, take_profit: float,
                           pattern: str, setup_strength: float, reasoning: str) -> Dict[str, Any]:
        """Create a standardized signal dictionary."""
        risk_reward = (take_profit - entry) / (entry - stop_loss) if direction == 'LONG' else (entry - take_profit) / (stop_loss - entry)
        
        # Calculate pip values (approximate)
        pip_multiplier = 10000 if symbol.replace('=X', '').replace('=F', '') in ['USDJPY', 'EURJPY', 'GBPJPY'] else 100000
        sl_pips = abs(entry - stop_loss) * pip_multiplier
        tp_pips = abs(take_profit - entry) * pip_multiplier
        
        # Determine session based on current time
        current_time = datetime.now(pytz.timezone('Asia/Singapore'))
        hour = current_time.hour
        if 8 <= hour < 16:
            session = "LONDON"
        elif 16 <= hour < 24:
            session = "NY"
        elif 0 <= hour < 8:
            session = "TOKYO"
        else:
            session = "SYDNEY"
        
        return {
            'symbol': symbol,
            'timeframe': timeframe,
            'direction': direction,
            'entry_price': entry,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'risk_reward': max(1.5, risk_reward),  # Ensure minimum 1.5R
            'sl_pips': sl_pips,
            'tp_pips': tp_pips,
            'pattern': pattern,
            'setup_type': pattern,  # Map pattern to setup_type for compatibility
            'setup_strength': setup_strength,
            'setup_index': self._get_next_setup_index(),
            'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
            'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
            'signal_type': 'scalp',
            'confidence': min(95.0, max(50.0, setup_strength * 20 + 60)),  # Convert strength to confidence %
            'raw_probability': setup_strength,
            'calibrated_probability': setup_strength,
            'binary_prediction': 1 if setup_strength > 0.6 else 0,
            'model_version': 'scalp-patterns-v1.0',
            'confluence_score': setup_strength,
            'quality_score': setup_strength * 10,
            'rank': self.setup_counter,
            'session': session,
            'market_structure': 'TREND' if setup_strength > 0.7 else 'RANGE',
            'reasoning': reasoning,
            'breakeven_win_rate': 0.6,
            'risk_percentage': 1.0,
            'reward_percentage': risk_reward,
            'entry_reason': f"SCALP {pattern} pattern detected on {timeframe}",
            'sl_reason': f"Pattern invalidation level",
            'tp_reason': f"Target based on {risk_reward:.1f}R setup",
            'features': {
                'timeframe': timeframe,
                'pattern': pattern,
                'strength': setup_strength
            }
        }
    
    def detect_patterns(self, data_1h: pd.DataFrame, data_15m: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """
        Detect scalping patterns using 1H context and 15min execution.
        
        Args:
            data_1h: 1-hour OHLCV data for context analysis
            data_15m: 15-minute OHLCV data for entry signals
            symbol: Trading symbol
            
        Returns:
            List of detected pattern signals
        """
        signals = []
        
        # Process 1H for context and 15min for entries
        # 1H data provides trend direction and major S/R levels
        if len(data_1h) >= 20:  # Need sufficient context data
            context_signals = self._detect_context_patterns(data_1h, symbol, '1h')
            
        # 15min data provides precise entry timing
        if len(data_15m) >= 30:  # Need sufficient entry data
            signals.extend(self._detect_smc_patterns(data_15m, symbol, '15m'))
            signals.extend(self._detect_price_action_patterns(data_15m, symbol, '15m'))
            signals.extend(self._detect_breakout_patterns(data_15m, symbol, '15m'))
        
        # Remove duplicates and filter by quality
        signals = self._deduplicate_signals(signals)
        
        return signals
    
    def _detect_context_patterns(self, data_1h: pd.DataFrame, symbol: str, timeframe: str) -> List[Dict[str, Any]]:
        """Detect major trend and S/R levels from 1H context."""
        context_signals = []
        
        if len(data_1h) < 20:
            return context_signals
            
        # Calculate trend direction from 1H
        data = data_1h.copy()
        data['ema20'] = data['close'].ewm(span=20).mean()
        data['ema50'] = data['close'].ewm(span=50).mean()
        
        # Identify major support/resistance levels
        highs = data['high'].rolling(window=10).max()
        lows = data['low'].rolling(window=10).min()
        
        # Store context for 15min analysis (this will be used by other methods)
        self.context = {
            'trend_direction': 'BULLISH' if data['ema20'].iloc[-1] > data['ema50'].iloc[-1] else 'BEARISH',
            'major_resistance': highs.iloc[-5:].max(),
            'major_support': lows.iloc[-5:].min(),
            'current_price': data['close'].iloc[-1]
        }
        
        return context_signals
    
    def _detect_smc_patterns(self, data: pd.DataFrame, symbol: str, timeframe: str) -> List[Dict[str, Any]]:
        """Detect SMC micro-setups."""
        signals = []
        
        if len(data) < 20:
            return signals
        
        # Calculate basic indicators
        data = data.copy()
        data['high_ma'] = data['high'].rolling(10).max()
        data['low_ma'] = data['low'].rolling(10).min()
        data['atr'] = self._calculate_atr(data)
        
        latest = data.iloc[-1]
        
        # Liquidity Sweep + BOS pattern
        liquidity_signal = self._detect_liquidity_sweep_bos(data, symbol, timeframe)
        if liquidity_signal:
            signals.append(liquidity_signal)
        
        # Breaker pattern
        breaker_signal = self._detect_breaker(data, symbol, timeframe)
        if breaker_signal:
            signals.append(breaker_signal)
        
        # FVG tap pattern
        fvg_signal = self._detect_fvg_tap(data, symbol, timeframe)
        if fvg_signal:
            signals.append(fvg_signal)
        
        return signals
    
    def _detect_liquidity_sweep_bos(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect liquidity sweep followed by break of structure."""
        if len(data) < 15:
            return None
        
        recent = data.tail(15)
        latest = recent.iloc[-1]
        
        # Look for liquidity sweep (false break followed by reversal)
        high_sweep = recent['high'].max()
        low_sweep = recent['low'].min()
        
        # Check for quick reversal after sweep
        last_5 = recent.tail(5)
        
        # Bullish setup: low sweep then quick recovery
        if (latest['close'] > latest['open'] and 
            latest['low'] <= low_sweep * 1.001 and  # Near the sweep low
            latest['close'] > recent['close'].iloc[-3]):  # Strong recovery
            
            entry = latest['close']
            stop_loss = low_sweep * 0.9985  # Below sweep with buffer
            take_profit = entry + 2 * (entry - stop_loss)
            
            return {
                'symbol': symbol,
                'timeframe': timeframe,
                'direction': 'LONG',
                'entry_price': entry,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'risk_reward': 2.0,
                'pattern': 'liquidity_sweep_bos',
                'setup_strength': 0.7,
                'setup_index': 1000,  # Use high index to avoid conflicts with SWING
                'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                'signal_type': 'scalp',
                'reasoning': f'Liquidity sweep at {low_sweep:.5f} followed by BOS recovery on {timeframe}'
            }
        
        # Bearish setup: high sweep then quick drop
        elif (latest['close'] < latest['open'] and 
              latest['high'] >= high_sweep * 0.999 and  # Near the sweep high
              latest['close'] < recent['close'].iloc[-3]):  # Strong drop
            
            entry = latest['close']
            stop_loss = high_sweep * 1.0015  # Above sweep with buffer
            take_profit = entry - 2 * (stop_loss - entry)
            
            return {
                'symbol': symbol,
                'timeframe': timeframe,
                'direction': 'SHORT',
                'entry_price': entry,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'risk_reward': 2.0,
                'pattern': 'liquidity_sweep_bos',
                'setup_strength': 0.7,
                'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                'signal_type': 'scalp',
                'reasoning': f'Liquidity sweep at {high_sweep:.5f} followed by BOS drop on {timeframe}'
            }
        
        return None
    
    def _detect_breaker(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect breaker block pattern."""
        if len(data) < 20:
            return None
        
        recent = data.tail(10)
        latest = recent.iloc[-1]
        
        # Look for strong move then retest
        prev_candles = recent.iloc[:-2]
        strong_bull = any(c['close'] > c['open'] * 1.002 for _, c in prev_candles.iterrows())
        strong_bear = any(c['close'] < c['open'] * 0.998 for _, c in prev_candles.iterrows())
        
        # Bullish breaker: after strong down move, find support at previous resistance
        if strong_bear and latest['close'] > latest['open']:
            resistance_level = prev_candles['high'].max()
            if abs(latest['low'] - resistance_level) / resistance_level < 0.003:  # Close to resistance level
                
                entry = latest['close']
                stop_loss = latest['low'] * 0.997
                take_profit = entry + 2 * (entry - stop_loss)
                
                return {
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'direction': 'LONG',
                    'entry_price': entry,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_reward': 2.0,
                    'pattern': 'breaker',
                    'setup_strength': 0.75,
                    'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                    'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                    'signal_type': 'scalp',
                    'reasoning': f'Breaker block retest at {resistance_level:.5f} on {timeframe}'
                }
        
        # Bearish breaker: after strong up move, find resistance at previous support
        elif strong_bull and latest['close'] < latest['open']:
            support_level = prev_candles['low'].min()
            if abs(latest['high'] - support_level) / support_level < 0.003:  # Close to support level
                
                entry = latest['close']
                stop_loss = latest['high'] * 1.003
                take_profit = entry - 2 * (stop_loss - entry)
                
                return {
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'direction': 'SHORT',
                    'entry_price': entry,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_reward': 2.0,
                    'pattern': 'breaker',
                    'setup_strength': 0.75,
                    'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                    'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                    'signal_type': 'scalp',
                    'reasoning': f'Breaker block retest at {support_level:.5f} on {timeframe}'
                }
        
        return None
    
    def _detect_fvg_tap(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect Fair Value Gap tap and continuation."""
        if len(data) < 15:
            return None
        
        recent = data.tail(15)
        latest = recent.iloc[-1]
        
        # Look for FVG (gap between candles)
        for i in range(len(recent) - 3):
            candle1 = recent.iloc[i]
            candle2 = recent.iloc[i + 1]
            candle3 = recent.iloc[i + 2]
            
            # Bullish FVG: gap between candle1 high and candle3 low
            if (candle2['close'] > candle2['open'] and  # Strong middle candle
                candle1['high'] < candle3['low']):  # Gap exists
                
                fvg_top = candle3['low']
                fvg_bottom = candle1['high']
                fvg_mid = (fvg_top + fvg_bottom) / 2
                
                # Check if recent price tapped the FVG
                if (latest['low'] <= fvg_top and latest['close'] > fvg_mid and
                    latest['close'] > latest['open']):  # Bullish continuation
                    
                    entry = latest['close']
                    stop_loss = fvg_bottom * 0.998
                    take_profit = entry + 2 * (entry - stop_loss)
                    
                    return {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'direction': 'LONG',
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_reward': 2.0,
                        'pattern': 'fvg_tap',
                        'setup_strength': 0.8,
                        'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                        'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                        'signal_type': 'scalp',
                        'reasoning': f'FVG tap at {fvg_mid:.5f} with bullish continuation on {timeframe}'
                    }
            
            # Bearish FVG: gap between candle1 low and candle3 high
            elif (candle2['close'] < candle2['open'] and  # Strong middle candle
                  candle1['low'] > candle3['high']):  # Gap exists
                
                fvg_bottom = candle3['high']
                fvg_top = candle1['low']
                fvg_mid = (fvg_top + fvg_bottom) / 2
                
                # Check if recent price tapped the FVG
                if (latest['high'] >= fvg_bottom and latest['close'] < fvg_mid and
                    latest['close'] < latest['open']):  # Bearish continuation
                    
                    entry = latest['close']
                    stop_loss = fvg_top * 1.002
                    take_profit = entry - 2 * (stop_loss - entry)
                    
                    return {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'direction': 'SHORT',
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_reward': 2.0,
                        'pattern': 'fvg_tap',
                        'setup_strength': 0.8,
                        'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                        'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                        'signal_type': 'scalp',
                        'reasoning': f'FVG tap at {fvg_mid:.5f} with bearish continuation on {timeframe}'
                    }
        
        return None
    
    def _detect_price_action_patterns(self, data: pd.DataFrame, symbol: str, timeframe: str) -> List[Dict[str, Any]]:
        """Detect classic price action patterns."""
        signals = []
        
        if len(data) < 20:
            return signals
        
        # Flag pattern
        flag_signal = self._detect_flag(data, symbol, timeframe)
        if flag_signal:
            signals.append(flag_signal)
        
        # Double top/bottom
        double_signal = self._detect_double_pattern(data, symbol, timeframe)
        if double_signal:
            signals.append(double_signal)
        
        # Triangle patterns
        triangle_signal = self._detect_triangle(data, symbol, timeframe)
        if triangle_signal:
            signals.append(triangle_signal)
        
        return signals
    
    def _detect_flag(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect flag pattern."""
        if len(data) < 15:
            return None
        
        recent = data.tail(15)
        latest = recent.iloc[-1]
        
        # Look for strong move followed by consolidation
        first_half = recent.iloc[:7]
        second_half = recent.iloc[7:]
        
        # Strong initial move
        first_range = first_half['high'].max() - first_half['low'].min()
        second_range = second_half['high'].max() - second_half['low'].min()
        
        # Flag: strong move then tight consolidation
        if first_range > second_range * 2:
            
            # Bullish flag: up move then sideways
            if first_half['close'].iloc[-1] > first_half['close'].iloc[0]:
                consolidation_high = second_half['high'].max()
                consolidation_low = second_half['low'].min()
                
                # Breakout above consolidation
                if latest['close'] > consolidation_high:
                    entry = latest['close']
                    stop_loss = consolidation_low * 0.998
                    flag_height = first_range
                    take_profit = entry + flag_height  # Flag pole projection
                    
                    # Ensure 2R minimum
                    risk = entry - stop_loss
                    if take_profit < entry + 2 * risk:
                        take_profit = entry + 2 * risk
                    
                    rr = (take_profit - entry) / risk if risk > 0 else 2.0
                    
                    return {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'direction': 'LONG',
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_reward': rr,
                        'pattern': 'flag',
                        'setup_strength': 0.75,
                        'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                        'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                        'signal_type': 'scalp',
                        'reasoning': f'Bullish flag breakout above {consolidation_high:.5f} on {timeframe}'
                    }
            
            # Bearish flag: down move then sideways
            elif first_half['close'].iloc[-1] < first_half['close'].iloc[0]:
                consolidation_high = second_half['high'].max()
                consolidation_low = second_half['low'].min()
                
                # Breakout below consolidation
                if latest['close'] < consolidation_low:
                    entry = latest['close']
                    stop_loss = consolidation_high * 1.002
                    flag_height = first_range
                    take_profit = entry - flag_height  # Flag pole projection
                    
                    # Ensure 2R minimum
                    risk = stop_loss - entry
                    if take_profit > entry - 2 * risk:
                        take_profit = entry - 2 * risk
                    
                    rr = (entry - take_profit) / risk if risk > 0 else 2.0
                    
                    return {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'direction': 'SHORT',
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_reward': rr,
                        'pattern': 'flag',
                        'setup_strength': 0.75,
                        'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                        'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                        'signal_type': 'scalp',
                        'reasoning': f'Bearish flag breakout below {consolidation_low:.5f} on {timeframe}'
                    }
        
        return None
    
    def _detect_double_pattern(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect double top/bottom patterns."""
        if len(data) < 20:
            return None
        
        recent = data.tail(20)
        latest = recent.iloc[-1]
        
        # Find potential double top
        highs = recent['high'].values
        high_peaks = []
        
        for i in range(2, len(highs) - 2):
            if highs[i] > highs[i-1] and highs[i] > highs[i-2] and highs[i] > highs[i+1] and highs[i] > highs[i+2]:
                high_peaks.append((i, highs[i]))
        
        # Double top: two similar highs with valley between
        if len(high_peaks) >= 2:
            peak1_idx, peak1_val = high_peaks[-2]
            peak2_idx, peak2_val = high_peaks[-1]
            
            if abs(peak1_val - peak2_val) / peak1_val < 0.01:  # Similar heights
                valley_low = recent.iloc[peak1_idx:peak2_idx]['low'].min()
                
                # Breakdown below valley - intelligent SL/TP based on pattern structure
                if latest['close'] < valley_low:
                    entry = latest['close']
                    
                    # Intelligent SL: Above the higher peak with small buffer
                    peak_resistance = max(peak1_val, peak2_val)
                    pattern_height = peak_resistance - valley_low
                    
                    # SL slightly above resistance with buffer based on pattern size
                    buffer_pct = min(0.002, pattern_height * 0.1)  # Dynamic buffer
                    stop_loss = peak_resistance * (1 + buffer_pct)
                    
                    # Calculate risk
                    risk_amount = stop_loss - entry
                    
                    # Intelligent TP: Project pattern height below breakout with minimum 2.5R
                    pattern_target = entry - pattern_height
                    rr_target = entry - (risk_amount * 2.5)  # 2.5R minimum
                    
                    # Use the closer target (more conservative)
                    take_profit = max(pattern_target, rr_target)
                    
                    # Ensure minimum 2:1 R:R
                    actual_rr = (entry - take_profit) / risk_amount
                    if actual_rr < 2.0:
                        take_profit = entry - (risk_amount * 2.0)
                    
                    # Adjust setup strength based on pattern quality
                    peak_similarity = 1 - (abs(peak1_val - peak2_val) / peak1_val)
                    setup_strength = 0.7 + (peak_similarity * 0.2)  # 0.7-0.9 range
                    
                    return self._create_signal_dict(
                        symbol=symbol,
                        timeframe=timeframe,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='double_top',
                        setup_strength=setup_strength,
                        reasoning=f'Double top breakdown below {valley_low:.5f} on {timeframe}'
                    )
        
        # Find potential double bottom
        lows = recent['low'].values
        low_valleys = []
        
        for i in range(2, len(lows) - 2):
            if lows[i] < lows[i-1] and lows[i] < lows[i-2] and lows[i] < lows[i+1] and lows[i] < lows[i+2]:
                low_valleys.append((i, lows[i]))
        
        # Double bottom: two similar lows with peak between
        if len(low_valleys) >= 2:
            valley1_idx, valley1_val = low_valleys[-2]
            valley2_idx, valley2_val = low_valleys[-1]
            
            if abs(valley1_val - valley2_val) / valley1_val < 0.01:  # Similar depths
                peak_high = recent.iloc[valley1_idx:valley2_idx]['high'].max()
                
                # Breakout above peak - intelligent SL/TP based on pattern structure
                if latest['close'] > peak_high:
                    entry = latest['close']
                    
                    # Intelligent SL: Below the lower valley with small buffer
                    valley_support = min(valley1_val, valley2_val)
                    pattern_height = peak_high - valley_support
                    
                    # SL slightly below support with buffer based on pattern size
                    buffer_pct = min(0.002, pattern_height * 0.1)  # Dynamic buffer
                    stop_loss = valley_support * (1 - buffer_pct)
                    
                    # Calculate risk
                    risk_amount = entry - stop_loss
                    
                    # Intelligent TP: Project pattern height above breakout with minimum 2.5R
                    pattern_target = entry + pattern_height
                    rr_target = entry + (risk_amount * 2.5)  # 2.5R minimum
                    
                    # Use the closer target (more conservative)
                    take_profit = min(pattern_target, rr_target)
                    
                    # Ensure minimum 2:1 R:R
                    actual_rr = (take_profit - entry) / risk_amount
                    if actual_rr < 2.0:
                        take_profit = entry + (risk_amount * 2.0)
                    
                    # Adjust setup strength based on pattern quality
                    valley_similarity = 1 - (abs(valley1_val - valley2_val) / valley1_val)
                    setup_strength = 0.7 + (valley_similarity * 0.2)  # 0.7-0.9 range
                    
                    return self._create_signal_dict(
                        symbol=symbol,
                        timeframe=timeframe,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='double_bottom',
                        setup_strength=setup_strength,
                        reasoning=f'Double bottom breakout above {peak_high:.5f} on {timeframe}'
                    )
        
        return None
    
    def _detect_triangle(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect triangle patterns."""
        if len(data) < 15:
            return None
        
        recent = data.tail(15)
        latest = recent.iloc[-1]
        
        # Simple triangle detection: converging highs and lows
        first_half = recent.iloc[:7]
        second_half = recent.iloc[7:]
        
        # Check for converging range
        first_range = first_half['high'].max() - first_half['low'].min()
        second_range = second_half['high'].max() - second_half['low'].min()
        
        if second_range < first_range * 0.7:  # Range is contracting
            triangle_high = second_half['high'].max()
            triangle_low = second_half['low'].min()
            
            # Upward breakout
            if latest['close'] > triangle_high:
                entry = latest['close']
                stop_loss = triangle_low * 0.998
                take_profit = entry + (entry - stop_loss) * 2
                
                return {
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'direction': 'LONG',
                    'entry_price': entry,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_reward': 2.0,
                    'pattern': 'triangle_ascending',
                    'setup_strength': 0.7,
                    'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                    'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                    'signal_type': 'scalp',
                    'reasoning': f'Triangle breakout above {triangle_high:.5f} on {timeframe}'
                }
            
            # Downward breakout
            elif latest['close'] < triangle_low:
                entry = latest['close']
                stop_loss = triangle_high * 1.002
                take_profit = entry - (stop_loss - entry) * 2
                
                return {
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'direction': 'SHORT',
                    'entry_price': entry,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_reward': 2.0,
                    'pattern': 'triangle_descending',
                    'setup_strength': 0.7,
                    'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                    'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                    'signal_type': 'scalp',
                    'reasoning': f'Triangle breakdown below {triangle_low:.5f} on {timeframe}'
                }
        
        return None
    
    def _detect_breakout_patterns(self, data: pd.DataFrame, symbol: str, timeframe: str) -> List[Dict[str, Any]]:
        """Detect breakout patterns like inside bars, NR patterns."""
        signals = []
        
        if len(data) < 10:
            return signals
        
        # Inside bar breakout
        inside_signal = self._detect_inside_bar(data, symbol, timeframe)
        if inside_signal:
            signals.append(inside_signal)
        
        # NR4/NR7 breakout
        nr_signal = self._detect_nr_breakout(data, symbol, timeframe)
        if nr_signal:
            signals.append(nr_signal)
        
        return signals
    
    def _detect_inside_bar(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect inside bar breakout."""
        if len(data) < 5:
            return None
        
        recent = data.tail(5)
        latest = recent.iloc[-1]
        mother_bar = recent.iloc[-2]
        
        # Inside bar: current bar's range is inside previous bar's range
        if (latest['high'] <= mother_bar['high'] and 
            latest['low'] >= mother_bar['low']):
            
            # Wait for breakout
            return None
        
        # Check if previous bar was an inside bar and now we have breakout
        if len(recent) >= 3:
            prev_bar = recent.iloc[-2]
            mother_bar = recent.iloc[-3]
            
            if (prev_bar['high'] <= mother_bar['high'] and 
                prev_bar['low'] >= mother_bar['low']):
                
                # Upward breakout
                if latest['close'] > mother_bar['high']:
                    entry = latest['close']
                    stop_loss = mother_bar['low'] * 0.998
                    take_profit = entry + (entry - stop_loss) * 2
                    
                    return {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'direction': 'LONG',
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_reward': 2.0,
                        'pattern': 'inside_bar_break',
                        'setup_strength': 0.7,
                        'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                        'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                        'signal_type': 'scalp',
                        'reasoning': f'Inside bar breakout above {mother_bar["high"]:.5f} on {timeframe}'
                    }
                
                # Downward breakout
                elif latest['close'] < mother_bar['low']:
                    entry = latest['close']
                    stop_loss = mother_bar['high'] * 1.002
                    take_profit = entry - (stop_loss - entry) * 2
                    
                    return {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'direction': 'SHORT',
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_reward': 2.0,
                        'pattern': 'inside_bar_break',
                        'setup_strength': 0.7,
                        'generated_at': datetime.now(pytz.timezone('Asia/Singapore')).isoformat(),
                        'valid_until': datetime.now(pytz.timezone('Asia/Singapore')) + timedelta(minutes=30),
                        'signal_type': 'scalp',
                        'reasoning': f'Inside bar breakdown below {mother_bar["low"]:.5f} on {timeframe}'
                    }
        
        return None
    
    def _detect_nr_breakout(self, data: pd.DataFrame, symbol: str, timeframe: str) -> Optional[Dict[str, Any]]:
        """Detect NR4/NR7 (Narrow Range) breakout."""
        if len(data) < 8:
            return None
        
        recent = data.tail(8)
        latest = recent.iloc[-1]
        
        # Calculate ranges
        recent = recent.copy()
        recent['range'] = recent['high'] - recent['low']
        
        # NR4: narrowest range in last 4 bars
        last_4 = recent.tail(4)
        nr4_bar = last_4.iloc[-2]  # Previous bar
        
        if nr4_bar['range'] == last_4['range'].min():
            # Breakout from NR4
            if latest['close'] > nr4_bar['high']:
                entry = latest['close']
                stop_loss = nr4_bar['low'] * 0.998
                take_profit = entry + (entry - stop_loss) * 2
                
                return self._create_signal_dict(
                    symbol=symbol,
                    timeframe=timeframe,
                    direction='LONG',
                    entry=entry,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    pattern='nr4_break',
                    setup_strength=0.65,
                    reasoning=f'NR4 breakout above {nr4_bar["high"]:.5f} on {timeframe}'
                )
            
            elif latest['close'] < nr4_bar['low']:
                entry = latest['close']
                stop_loss = nr4_bar['high'] * 1.002
                take_profit = entry - (stop_loss - entry) * 2
                
                return self._create_signal_dict(
                    symbol=symbol,
                    timeframe=timeframe,
                    direction='SHORT',
                    entry=entry,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    pattern='nr4_break',
                    setup_strength=0.65,
                    reasoning=f'NR4 breakdown below {nr4_bar["low"]:.5f} on {timeframe}'
                )
        
        return None
    
    def _calculate_atr(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range."""
        high = data['high']
        low = data['low'] 
        close = data['close'].shift(1)
        
        tr1 = high - low
        tr2 = (high - close).abs()
        tr3 = (low - close).abs()
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        
        return atr
    
    def _deduplicate_signals(self, signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate signals for the same symbol/pattern/timeframe."""
        if not signals:
            return signals
        
        # Group by symbol, pattern, timeframe
        seen = set()
        unique_signals = []
        
        for signal in signals:
            key = (signal['symbol'], signal['pattern'], signal['timeframe'], signal['direction'])
            if key not in seen:
                seen.add(key)
                unique_signals.append(signal)
        
        return unique_signals
