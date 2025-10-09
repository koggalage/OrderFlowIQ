"""
DAY Pattern Detection
Detects higher timeframe patterns and confluence for day trading.
Focuses on 4H context with 1H execution patterns.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import pytz

class DayPatternDetector:
    """Detects day trading patterns with multi-timeframe confluence."""
    
    def __init__(self):
        self.patterns = [
            'double_top',
            'double_bottom',
            'head_shoulders',
            'inv_head_shoulders',
            'triple_top',
            'triple_bottom',
            'ascending_triangle',
            'descending_triangle',
            'symmetrical_triangle',
            'rising_wedge',
            'falling_wedge',
            'bullish_flag',
            'bearish_flag',
            'cup_and_handle',
            'inverse_cup_handle',
            'trendline_break',
            'support_resistance_break',
            'channel_break',
            'liquidity_sweep_4h',
            'institutional_candle',
            'bos_4h_1h_confluence',
            'choch_pattern',
            'fvg_confluence',
            'order_block_retest',
            'breaker_block_4h'
        ]
        self.setup_counter = 2000  # Start from 2000 to avoid conflicts with SCALP/SWING
    
    def _get_next_setup_index(self) -> int:
        """Get next setup index for DAY signals."""
        self.setup_counter += 1
        return self.setup_counter
    
    def detect_patterns(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """
        Detect day trading patterns with 4H context and 1H execution.
        
        Args:
            data_4h: 4-hour OHLCV data for context
            data_1h: 1-hour OHLCV data for execution
            symbol: Trading symbol
            
        Returns:
            List of detected pattern signals with confluence
        """
        signals = []
        
        if len(data_4h) < 20 or len(data_1h) < 50:
            return signals
        
        # Add technical indicators
        data_4h = self._add_indicators(data_4h.copy())
        data_1h = self._add_indicators(data_1h.copy())
        
        # Detect classic patterns on 4H
        signals.extend(self._detect_classic_patterns(data_4h, data_1h, symbol))
        
        # Detect SMC patterns with confluence
        signals.extend(self._detect_smc_confluence(data_4h, data_1h, symbol))
        
        # Detect trendline breaks with confluence
        signals.extend(self._detect_trendline_confluence(data_4h, data_1h, symbol))
        
        # Remove duplicates and enhance with confluence scoring
        signals = self._deduplicate_and_score(signals)
        
        return signals
    
    def _add_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators to the dataframe."""
        # Moving averages
        data['sma_20'] = data['close'].rolling(20).mean()
        data['sma_50'] = data['close'].rolling(50).mean()
        data['ema_20'] = data['close'].ewm(span=20).mean()
        
        # ATR for volatility
        data['tr'] = np.maximum(
            data['high'] - data['low'],
            np.maximum(
                abs(data['high'] - data['close'].shift(1)),
                abs(data['low'] - data['close'].shift(1))
            )
        )
        data['atr'] = data['tr'].rolling(14).mean()
        
        # Support/Resistance levels
        data['resistance'] = data['high'].rolling(20).max()
        data['support'] = data['low'].rolling(20).min()
        
        # RSI
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        data['rsi'] = 100 - (100 / (1 + rs))
        
        return data
    
    def _detect_classic_patterns(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect classic chart patterns."""
        signals = []
        
        # Double Top/Bottom patterns
        double_patterns = self._detect_double_patterns(data_4h, data_1h, symbol)
        signals.extend(double_patterns)
        
        # Head and Shoulders patterns
        hs_patterns = self._detect_head_shoulders(data_4h, data_1h, symbol)
        signals.extend(hs_patterns)
        
        # Triangle patterns
        triangle_patterns = self._detect_triangles(data_4h, data_1h, symbol)
        signals.extend(triangle_patterns)
        
        # Wedge patterns
        wedge_patterns = self._detect_wedges(data_4h, data_1h, symbol)
        signals.extend(wedge_patterns)
        
        # Flag patterns
        flag_patterns = self._detect_flags(data_4h, data_1h, symbol)
        signals.extend(flag_patterns)
        
        return signals
    
    def _detect_double_patterns(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect double top and double bottom patterns."""
        signals = []
        
        if len(data_4h) < 30:
            return signals
        
        recent_4h = data_4h.tail(30)
        recent_1h = data_1h.tail(50)
        
        # Double Top Detection
        highs = recent_4h['high'].values
        peaks = []
        for i in range(2, len(highs) - 2):
            if highs[i] > highs[i-1] and highs[i] > highs[i-2] and highs[i] > highs[i+1] and highs[i] > highs[i+2]:
                peaks.append((i, highs[i]))
        
        if len(peaks) >= 2:
            last_two_peaks = peaks[-2:]
            peak1_idx, peak1_val = last_two_peaks[0]
            peak2_idx, peak2_val = last_two_peaks[1]
            
            # Check if peaks are roughly equal (within 1%)
            if abs(peak1_val - peak2_val) / peak1_val < 0.01:
                # Find the valley between peaks
                valley_start = peak1_idx + 1
                valley_end = peak2_idx
                valley_low = recent_4h.iloc[valley_start:valley_end]['low'].min()
                
                # Check if current price is breaking below valley (neckline)
                current_price = recent_1h.iloc[-1]['close']
                if current_price < valley_low:
                    entry = current_price
                    stop_loss = min(peak1_val, peak2_val) * 1.005  # Above the peaks
                    target_distance = abs(peak1_val - valley_low)
                    take_profit = entry - target_distance  # Pattern target
                    
                    confluence_factors = ['double_top_4h', 'neckline_break']
                    if current_price < recent_4h['sma_20'].iloc[-1]:
                        confluence_factors.append('below_ma20')
                    if recent_4h['rsi'].iloc[-1] > 50:
                        confluence_factors.append('rsi_bearish')
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='double_top',
                        confluence_factors=confluence_factors,
                        reasoning=f'Double top pattern at {peak1_val:.5f}/{peak2_val:.5f} with neckline break at {valley_low:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        # Double Bottom Detection
        lows = recent_4h['low'].values
        troughs = []
        for i in range(2, len(lows) - 2):
            if lows[i] < lows[i-1] and lows[i] < lows[i-2] and lows[i] < lows[i+1] and lows[i] < lows[i+2]:
                troughs.append((i, lows[i]))
        
        if len(troughs) >= 2:
            last_two_troughs = troughs[-2:]
            trough1_idx, trough1_val = last_two_troughs[0]
            trough2_idx, trough2_val = last_two_troughs[1]
            
            # Check if troughs are roughly equal (within 1%)
            if abs(trough1_val - trough2_val) / trough1_val < 0.01:
                # Find the peak between troughs
                peak_start = trough1_idx + 1
                peak_end = trough2_idx
                peak_high = recent_4h.iloc[peak_start:peak_end]['high'].max()
                
                # Check if current price is breaking above peak (neckline)
                current_price = recent_1h.iloc[-1]['close']
                if current_price > peak_high:
                    entry = current_price
                    stop_loss = max(trough1_val, trough2_val) * 0.995  # Below the troughs
                    target_distance = abs(peak_high - trough1_val)
                    take_profit = entry + target_distance  # Pattern target
                    
                    confluence_factors = ['double_bottom_4h', 'neckline_break']
                    if current_price > recent_4h['sma_20'].iloc[-1]:
                        confluence_factors.append('above_ma20')
                    if recent_4h['rsi'].iloc[-1] < 50:
                        confluence_factors.append('rsi_bullish')
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='double_bottom',
                        confluence_factors=confluence_factors,
                        reasoning=f'Double bottom pattern at {trough1_val:.5f}/{trough2_val:.5f} with neckline break at {peak_high:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        return signals
    
    def _detect_head_shoulders(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect head and shoulders patterns."""
        signals = []
        
        if len(data_4h) < 25:
            return signals
        
        recent_4h = data_4h.tail(25)
        recent_1h = data_1h.tail(50)
        
        # Find significant peaks for head and shoulders
        highs = recent_4h['high'].values
        peaks = []
        for i in range(3, len(highs) - 3):
            if (highs[i] > highs[i-1] and highs[i] > highs[i-2] and highs[i] > highs[i-3] and
                highs[i] > highs[i+1] and highs[i] > highs[i+2] and highs[i] > highs[i+3]):
                peaks.append((i, highs[i]))
        
        if len(peaks) >= 3:
            # Check last 3 peaks for head and shoulders
            last_three = peaks[-3:]
            left_shoulder_idx, left_shoulder = last_three[0]
            head_idx, head = last_three[1]
            right_shoulder_idx, right_shoulder = last_three[2]
            
            # Validate head and shoulders structure
            if (head > left_shoulder * 1.01 and head > right_shoulder * 1.01 and
                abs(left_shoulder - right_shoulder) / left_shoulder < 0.02):
                
                # Find neckline (lows between shoulders and head)
                left_valley_low = recent_4h.iloc[left_shoulder_idx:head_idx]['low'].min()
                right_valley_low = recent_4h.iloc[head_idx:right_shoulder_idx]['low'].min()
                neckline = max(left_valley_low, right_valley_low)
                
                current_price = recent_1h.iloc[-1]['close']
                if current_price < neckline:
                    entry = current_price
                    stop_loss = head * 1.005
                    target_distance = abs(head - neckline)
                    take_profit = entry - target_distance
                    
                    confluence_factors = ['head_shoulders_4h', 'neckline_break']
                    if recent_4h['rsi'].iloc[-1] > 60:
                        confluence_factors.append('rsi_overbought')
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='head_shoulders',
                        confluence_factors=confluence_factors,
                        reasoning=f'Head and shoulders pattern with head at {head:.5f} and neckline break at {neckline:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        # Inverse Head and Shoulders
        lows = recent_4h['low'].values
        troughs = []
        for i in range(3, len(lows) - 3):
            if (lows[i] < lows[i-1] and lows[i] < lows[i-2] and lows[i] < lows[i-3] and
                lows[i] < lows[i+1] and lows[i] < lows[i+2] and lows[i] < lows[i+3]):
                troughs.append((i, lows[i]))
        
        if len(troughs) >= 3:
            last_three = troughs[-3:]
            left_shoulder_idx, left_shoulder = last_three[0]
            head_idx, head = last_three[1]
            right_shoulder_idx, right_shoulder = last_three[2]
            
            if (head < left_shoulder * 0.99 and head < right_shoulder * 0.99 and
                abs(left_shoulder - right_shoulder) / left_shoulder < 0.02):
                
                left_valley_high = recent_4h.iloc[left_shoulder_idx:head_idx]['high'].max()
                right_valley_high = recent_4h.iloc[head_idx:right_shoulder_idx]['high'].max()
                neckline = min(left_valley_high, right_valley_high)
                
                current_price = recent_1h.iloc[-1]['close']
                if current_price > neckline:
                    entry = current_price
                    stop_loss = head * 0.995
                    target_distance = abs(neckline - head)
                    take_profit = entry + target_distance
                    
                    confluence_factors = ['inv_head_shoulders_4h', 'neckline_break']
                    if recent_4h['rsi'].iloc[-1] < 40:
                        confluence_factors.append('rsi_oversold')
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='inv_head_shoulders',
                        confluence_factors=confluence_factors,
                        reasoning=f'Inverse head and shoulders with head at {head:.5f} and neckline break at {neckline:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        return signals
    
    def _detect_triangles(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect triangle patterns."""
        signals = []
        
        if len(data_4h) < 20:
            return signals
        
        recent_4h = data_4h.tail(20)
        recent_1h = data_1h.tail(40)
        
        # Detect ascending triangle
        resistance_levels = []
        support_levels = []
        
        for i in range(5, len(recent_4h) - 1):
            # Check for resistance (similar highs)
            if (recent_4h.iloc[i]['high'] >= recent_4h.iloc[i-1]['high'] * 0.995 and
                recent_4h.iloc[i]['high'] <= recent_4h.iloc[i-1]['high'] * 1.005):
                resistance_levels.append(recent_4h.iloc[i]['high'])
            
            # Check for ascending support (higher lows)
            if (i > 5 and recent_4h.iloc[i]['low'] > recent_4h.iloc[i-5]['low'] * 1.001):
                support_levels.append(recent_4h.iloc[i]['low'])
        
        if len(resistance_levels) >= 2 and len(support_levels) >= 2:
            resistance = np.mean(resistance_levels[-2:])
            current_price = recent_1h.iloc[-1]['close']
            
            # Breakout above resistance
            if current_price > resistance * 1.001:
                entry = current_price
                stop_loss = min(support_levels[-2:]) * 0.995
                target_distance = abs(resistance - stop_loss)
                take_profit = entry + target_distance
                
                confluence_factors = ['ascending_triangle_4h', 'resistance_break']
                
                signal = self._create_signal_dict(
                    symbol=symbol,
                    direction='LONG',
                    entry=entry,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    pattern='ascending_triangle',
                    confluence_factors=confluence_factors,
                    reasoning=f'Ascending triangle breakout above {resistance:.5f}'
                )
                if signal:  # Only add valid signals
                    signals.append(signal)
        
        return signals
    
    def _detect_wedges(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect wedge patterns."""
        signals = []
        
        if len(data_4h) < 15:
            return signals
        
        recent_4h = data_4h.tail(15)
        recent_1h = data_1h.tail(30)
        
        # Calculate trend lines
        highs = recent_4h['high'].values
        lows = recent_4h['low'].values
        x = np.arange(len(highs))
        
        # Linear regression for trend lines
        high_slope = np.polyfit(x, highs, 1)[0]
        low_slope = np.polyfit(x, lows, 1)[0]
        
        current_price = recent_1h.iloc[-1]['close']
        
        # Rising wedge (bearish) - both lines rising, but resistance rising slower
        if high_slope > 0 and low_slope > 0 and low_slope > high_slope:
            resistance_line = np.polyval(np.polyfit(x, highs, 1), len(x))
            support_line = np.polyval(np.polyfit(x, lows, 1), len(x))
            
            # Breakdown below support
            if current_price < support_line * 0.999:
                entry = current_price
                stop_loss = resistance_line * 1.005
                target_distance = abs(resistance_line - support_line)
                take_profit = entry - target_distance
                
                confluence_factors = ['rising_wedge_4h', 'support_break']
                
                signal = self._create_signal_dict(
                    symbol=symbol,
                    direction='SHORT',
                    entry=entry,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    pattern='rising_wedge',
                    confluence_factors=confluence_factors,
                    reasoning=f'Rising wedge breakdown below {support_line:.5f}'
                )
                if signal:  # Only add valid signals
                    signals.append(signal)
        
        # Falling wedge (bullish) - both lines falling, but support falling slower  
        elif high_slope < 0 and low_slope < 0 and abs(low_slope) < abs(high_slope):
            resistance_line = np.polyval(np.polyfit(x, highs, 1), len(x))
            support_line = np.polyval(np.polyfit(x, lows, 1), len(x))
            
            # Breakout above resistance
            if current_price > resistance_line * 1.001:
                entry = current_price
                stop_loss = support_line * 0.995
                target_distance = abs(resistance_line - support_line)
                take_profit = entry + target_distance
                
                confluence_factors = ['falling_wedge_4h', 'resistance_break']
                
                signal = self._create_signal_dict(
                    symbol=symbol,
                    direction='LONG',
                    entry=entry,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    pattern='falling_wedge',
                    confluence_factors=confluence_factors,
                    reasoning=f'Falling wedge breakout above {resistance_line:.5f}'
                )
                if signal:  # Only add valid signals
                    signals.append(signal)
        
        return signals
    
    def _detect_flags(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect flag patterns."""
        signals = []
        
        if len(data_4h) < 15:
            return signals
        
        recent_4h = data_4h.tail(15)
        recent_1h = data_1h.tail(30)
        
        # Look for strong initial move (flagpole)
        price_change = (recent_4h.iloc[-1]['close'] - recent_4h.iloc[0]['close']) / recent_4h.iloc[0]['close']
        
        # Bullish flag - after strong upward move
        if price_change > 0.05:  # 5% move up
            # Look for consolidation (flag)
            last_5_candles = recent_4h.tail(5)
            consolidation_range = (last_5_candles['high'].max() - last_5_candles['low'].min()) / last_5_candles['close'].mean()
            
            if consolidation_range < 0.02:  # Small consolidation range
                current_price = recent_1h.iloc[-1]['close']
                flag_high = last_5_candles['high'].max()
                
                # Breakout above flag
                if current_price > flag_high * 1.001:
                    entry = current_price
                    stop_loss = last_5_candles['low'].min() * 0.995
                    flagpole_height = abs(recent_4h.iloc[-6]['close'] - recent_4h.iloc[0]['close'])
                    take_profit = entry + flagpole_height
                    
                    confluence_factors = ['bullish_flag_4h', 'consolidation_break']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='bullish_flag',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bullish flag breakout after {price_change*100:.1f}% move'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        # Bearish flag - after strong downward move
        elif price_change < -0.05:  # 5% move down
            last_5_candles = recent_4h.tail(5)
            consolidation_range = (last_5_candles['high'].max() - last_5_candles['low'].min()) / last_5_candles['close'].mean()
            
            if consolidation_range < 0.02:
                current_price = recent_1h.iloc[-1]['close']
                flag_low = last_5_candles['low'].min()
                
                # Breakdown below flag
                if current_price < flag_low * 0.999:
                    entry = current_price
                    stop_loss = last_5_candles['high'].max() * 1.005
                    flagpole_height = abs(recent_4h.iloc[0]['close'] - recent_4h.iloc[-6]['close'])
                    take_profit = entry - flagpole_height
                    
                    confluence_factors = ['bearish_flag_4h', 'consolidation_break']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='bearish_flag',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bearish flag breakdown after {price_change*100:.1f}% move'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        return signals
    
    def _detect_smc_confluence(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect SMC patterns with multi-timeframe confluence."""
        signals = []
        
        # BOS/ChoCH with confluence
        bos_signals = self._detect_bos_confluence(data_4h, data_1h, symbol)
        signals.extend(bos_signals)
        
        # Order block retests
        ob_signals = self._detect_order_block_retest(data_4h, data_1h, symbol)
        signals.extend(ob_signals)
        
        # FVG with confluence
        fvg_signals = self._detect_fvg_confluence(data_4h, data_1h, symbol)
        signals.extend(fvg_signals)
        
        return signals
    
    def _detect_bos_confluence(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect Break of Structure with confluence."""
        signals = []
        
        if len(data_4h) < 10 or len(data_1h) < 20:
            return signals
        
        recent_4h = data_4h.tail(10)
        recent_1h = data_1h.tail(20)
        
        # Find recent swing highs/lows on 4H
        swing_highs_4h = []
        swing_lows_4h = []
        
        for i in range(2, len(recent_4h) - 2):
            # Swing high
            if (recent_4h.iloc[i]['high'] > recent_4h.iloc[i-1]['high'] and 
                recent_4h.iloc[i]['high'] > recent_4h.iloc[i-2]['high'] and
                recent_4h.iloc[i]['high'] > recent_4h.iloc[i+1]['high'] and 
                recent_4h.iloc[i]['high'] > recent_4h.iloc[i+2]['high']):
                swing_highs_4h.append(recent_4h.iloc[i]['high'])
            
            # Swing low
            if (recent_4h.iloc[i]['low'] < recent_4h.iloc[i-1]['low'] and 
                recent_4h.iloc[i]['low'] < recent_4h.iloc[i-2]['low'] and
                recent_4h.iloc[i]['low'] < recent_4h.iloc[i+1]['low'] and 
                recent_4h.iloc[i]['low'] < recent_4h.iloc[i+2]['low']):
                swing_lows_4h.append(recent_4h.iloc[i]['low'])
        
        current_price = recent_1h.iloc[-1]['close']
        
        # Bullish BOS - breaking above recent swing high
        if swing_highs_4h and current_price > max(swing_highs_4h):
            entry = current_price
            stop_loss = min(swing_lows_4h) if swing_lows_4h else current_price * 0.98
            take_profit = entry + 2 * (entry - stop_loss)
            
            confluence_factors = ['bos_4h_bullish', 'swing_high_break']
            if current_price > recent_4h['sma_20'].iloc[-1]:
                confluence_factors.append('above_4h_ma20')
            if recent_1h['close'].iloc[-1] > recent_1h['close'].iloc[-5]:
                confluence_factors.append('1h_momentum')
            
            signal = self._create_signal_dict(
                symbol=symbol,
                direction='LONG',
                entry=entry,
                stop_loss=stop_loss,
                take_profit=take_profit,
                pattern='bos_4h_1h_confluence',
                confluence_factors=confluence_factors,
                reasoning=f'Bullish BOS breaking 4H swing high at {max(swing_highs_4h):.5f} with 1H confirmation'
            )
            if signal:  # Only add valid signals
                signals.append(signal)
        
        # Bearish BOS - breaking below recent swing low
        elif swing_lows_4h and current_price < min(swing_lows_4h):
            entry = current_price
            stop_loss = max(swing_highs_4h) if swing_highs_4h else current_price * 1.02
            take_profit = entry - 2 * (stop_loss - entry)
            
            confluence_factors = ['bos_4h_bearish', 'swing_low_break']
            if current_price < recent_4h['sma_20'].iloc[-1]:
                confluence_factors.append('below_4h_ma20')
            if recent_1h['close'].iloc[-1] < recent_1h['close'].iloc[-5]:
                confluence_factors.append('1h_momentum')
            
            signal = self._create_signal_dict(
                symbol=symbol,
                direction='SHORT',
                entry=entry,
                stop_loss=stop_loss,
                take_profit=take_profit,
                pattern='bos_4h_1h_confluence',
                confluence_factors=confluence_factors,
                reasoning=f'Bearish BOS breaking 4H swing low at {min(swing_lows_4h):.5f} with 1H confirmation'
            )
            if signal:  # Only add valid signals
                signals.append(signal)
        
        return signals
    
    def _detect_order_block_retest(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect order block retest patterns."""
        signals = []
        
        # Find institutional candles (large body candles)
        recent_4h = data_4h.tail(15)
        
        for i in range(len(recent_4h) - 5, len(recent_4h) - 1):
            candle = recent_4h.iloc[i]
            body_size = abs(candle['close'] - candle['open'])
            candle_range = candle['high'] - candle['low']
            
            # Large bullish institutional candle
            if (body_size / candle_range > 0.7 and 
                candle['close'] > candle['open'] and
                body_size > recent_4h['atr'].iloc[i] * 1.5):
                
                # Check for retest on 1H
                ob_top = candle['high']
                ob_bottom = candle['low']
                current_price = data_1h.iloc[-1]['close']
                
                # Price retesting the order block from above
                if ob_bottom <= current_price <= ob_top:
                    entry = current_price
                    stop_loss = ob_bottom * 0.995
                    take_profit = entry + 2 * (entry - stop_loss)
                    
                    confluence_factors = ['order_block_retest_4h', 'institutional_candle']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='order_block_retest',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bullish order block retest at {ob_bottom:.5f}-{ob_top:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
            
            # Large bearish institutional candle
            elif (body_size / candle_range > 0.7 and 
                  candle['close'] < candle['open'] and
                  body_size > recent_4h['atr'].iloc[i] * 1.5):
                
                ob_top = candle['high']
                ob_bottom = candle['low']
                current_price = data_1h.iloc[-1]['close']
                
                # Price retesting the order block from below
                if ob_bottom <= current_price <= ob_top:
                    entry = current_price
                    stop_loss = ob_top * 1.005
                    take_profit = entry - 2 * (stop_loss - entry)
                    
                    confluence_factors = ['order_block_retest_4h', 'institutional_candle']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='order_block_retest',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bearish order block retest at {ob_bottom:.5f}-{ob_top:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        return signals
    
    def _detect_fvg_confluence(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect Fair Value Gap with confluence."""
        signals = []
        
        # Look for FVGs on 4H timeframe
        recent_4h = data_4h.tail(10)
        
        for i in range(2, len(recent_4h)):
            # Bullish FVG: gap between candle[i-2].high and candle[i].low
            if (recent_4h.iloc[i]['low'] > recent_4h.iloc[i-2]['high'] and
                recent_4h.iloc[i-1]['close'] > recent_4h.iloc[i-1]['open']):  # Middle candle is bullish
                
                fvg_bottom = recent_4h.iloc[i-2]['high']
                fvg_top = recent_4h.iloc[i]['low']
                current_price = data_1h.iloc[-1]['close']
                
                # Price retesting the FVG
                if fvg_bottom <= current_price <= fvg_top:
                    entry = current_price
                    stop_loss = fvg_bottom * 0.995
                    take_profit = entry + 2 * (entry - stop_loss)
                    
                    confluence_factors = ['fvg_retest_4h', 'price_inefficiency']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='fvg_confluence',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bullish FVG retest at {fvg_bottom:.5f}-{fvg_top:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
            
            # Bearish FVG: gap between candle[i].high and candle[i-2].low
            elif (recent_4h.iloc[i]['high'] < recent_4h.iloc[i-2]['low'] and
                  recent_4h.iloc[i-1]['close'] < recent_4h.iloc[i-1]['open']):  # Middle candle is bearish
                
                fvg_top = recent_4h.iloc[i-2]['low']
                fvg_bottom = recent_4h.iloc[i]['high']
                current_price = data_1h.iloc[-1]['close']
                
                # Price retesting the FVG
                if fvg_bottom <= current_price <= fvg_top:
                    entry = current_price
                    stop_loss = fvg_top * 1.005
                    take_profit = entry - 2 * (stop_loss - entry)
                    
                    confluence_factors = ['fvg_retest_4h', 'price_inefficiency']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='fvg_confluence',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bearish FVG retest at {fvg_bottom:.5f}-{fvg_top:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        return signals
    
    def _detect_trendline_confluence(self, data_4h: pd.DataFrame, data_1h: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Detect trendline breaks with confluence."""
        signals = []
        
        if len(data_4h) < 15:
            return signals
        
        recent_4h = data_4h.tail(15)
        
        # Find potential trendline points
        highs = []
        lows = []
        
        for i in range(2, len(recent_4h) - 2):
            # Swing highs
            if (recent_4h.iloc[i]['high'] > recent_4h.iloc[i-1]['high'] and 
                recent_4h.iloc[i]['high'] > recent_4h.iloc[i+1]['high']):
                highs.append((i, recent_4h.iloc[i]['high']))
            
            # Swing lows
            if (recent_4h.iloc[i]['low'] < recent_4h.iloc[i-1]['low'] and 
                recent_4h.iloc[i]['low'] < recent_4h.iloc[i+1]['low']):
                lows.append((i, recent_4h.iloc[i]['low']))
        
        current_price = data_1h.iloc[-1]['close']
        
        # Check for trendline breaks
        if len(highs) >= 2:
            # Descending trendline (resistance)
            h1_idx, h1_price = highs[-2]
            h2_idx, h2_price = highs[-1]
            
            if h2_price < h1_price:  # Descending
                # Calculate trendline value at current position
                slope = (h2_price - h1_price) / (h2_idx - h1_idx)
                current_trendline = h2_price + slope * (len(recent_4h) - 1 - h2_idx)
                
                # Breakout above descending trendline
                if current_price > current_trendline * 1.002:
                    entry = current_price
                    stop_loss = min([low[1] for low in lows[-2:]]) if len(lows) >= 2 else current_price * 0.98
                    take_profit = entry + 2 * (entry - stop_loss)
                    
                    confluence_factors = ['trendline_break_4h', 'resistance_break']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='LONG',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='trendline_break',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bullish break of descending trendline at {current_trendline:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        if len(lows) >= 2:
            # Ascending trendline (support)
            l1_idx, l1_price = lows[-2]
            l2_idx, l2_price = lows[-1]
            
            if l2_price > l1_price:  # Ascending
                # Calculate trendline value at current position
                slope = (l2_price - l1_price) / (l2_idx - l1_idx)
                current_trendline = l2_price + slope * (len(recent_4h) - 1 - l2_idx)
                
                # Breakdown below ascending trendline
                if current_price < current_trendline * 0.998:
                    entry = current_price
                    stop_loss = max([high[1] for high in highs[-2:]]) if len(highs) >= 2 else current_price * 1.02
                    take_profit = entry - 2 * (stop_loss - entry)
                    
                    confluence_factors = ['trendline_break_4h', 'support_break']
                    
                    signal = self._create_signal_dict(
                        symbol=symbol,
                        direction='SHORT',
                        entry=entry,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        pattern='trendline_break',
                        confluence_factors=confluence_factors,
                        reasoning=f'Bearish break of ascending trendline at {current_trendline:.5f}'
                    )
                    if signal:  # Only add valid signals
                        signals.append(signal)
        
        return signals
    
    def _create_signal_dict(self, symbol: str, direction: str, entry: float, 
                           stop_loss: float, take_profit: float, pattern: str,
                           confluence_factors: List[str], reasoning: str) -> Dict[str, Any]:
        """Create a standardized DAY signal dictionary."""
        
        # Validate inputs
        if entry <= 0 or stop_loss <= 0 or take_profit <= 0:
            return None
        
        # Calculate risk/reward ratio
        if direction == 'LONG':
            risk = entry - stop_loss
            reward = take_profit - entry
        else:
            risk = stop_loss - entry
            reward = entry - take_profit
        
        # Validate direction logic
        if direction == 'LONG' and (stop_loss >= entry or take_profit <= entry):
            return None
        if direction == 'SHORT' and (stop_loss <= entry or take_profit >= entry):
            return None
        
        # Calculate R:R ratio
        rr_ratio = reward / risk if risk > 0 else 2.0
        
        # Enforce minimum R:R ratio of 2.0 for DAY trading
        min_rr = 2.0
        if rr_ratio < min_rr:
            # Adjust take profit to meet minimum R:R
            if direction == 'LONG':
                take_profit = entry + (risk * min_rr)
            else:
                take_profit = entry - (risk * min_rr)
            rr_ratio = min_rr
        
        # Calculate confluence score
        confluence_score = min(1.0, 0.4 + (len(confluence_factors) * 0.15))
        
        # Calculate pip values with proper multipliers for different instruments
        if 'JPY' in symbol:
            pip_multiplier = 100  # JPY pairs: 1 pip = 0.01
        elif 'GC' in symbol or 'GOLD' in symbol.upper() or 'XAU' in symbol:
            pip_multiplier = 10   # Gold: 1 pip = 0.10 (for futures and spot gold)
        elif 'BZ' in symbol or 'CL' in symbol or 'OIL' in symbol.upper():
            pip_multiplier = 1    # Crude Oil: 1 pip = 1.00 (whole dollar movements)
        else:
            pip_multiplier = 10000  # Major pairs: 1 pip = 0.0001
        
        sl_pips = abs(entry - stop_loss) * pip_multiplier
        tp_pips = abs(take_profit - entry) * pip_multiplier
        
        # Get validity period (6 hours for DAY signals)
        singapore_tz = pytz.timezone('Asia/Singapore')
        valid_until = datetime.now(singapore_tz) + timedelta(hours=6)
        # Convert to naive datetime for SQLite compatibility
        valid_until_naive = valid_until.replace(tzinfo=None)
        
        return {
            'symbol': symbol,
            'timeframe': '1h',
            'context_timeframe': '4h',
            'direction': direction,
            'entry_price': entry,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'risk_reward': rr_ratio,
            'rr_ratio': rr_ratio,
            'sl_pips': sl_pips,
            'tp_pips': tp_pips,
            'pattern': pattern,
            'setup_type': pattern,
            'confluence_factors': confluence_factors,
            'confluence_score': confluence_score,
            'setup_strength': confluence_score,
            'setup_index': self._get_next_setup_index(),
            'generated_at': datetime.now(singapore_tz).isoformat(),
            'valid_until': valid_until_naive,  # Use naive datetime for SQLite
            'signal_type': 'DAY',
            'confidence': min(95.0, max(60.0, confluence_score * 30 + 60)),
            'raw_probability': confluence_score,
            'calibrated_probability': confluence_score,
            'binary_prediction': 1 if confluence_score > 0.6 else 0,
            'model_version': 'day-confluence-v1.0',
            'quality_score': confluence_score * 10,
            'rank': self.setup_counter,
            'session': self._get_trading_session(),
            'market_structure': 'TREND' if confluence_score > 0.7 else 'RANGE',
            'reasoning': reasoning,
            'breakeven_win_rate': round(100 / (1 + rr_ratio), 1),
            'risk_percentage': 1.5,  # Default for day trading
            'reward_percentage': 1.5 * rr_ratio,
            'entry_reason': f"DAY {pattern} with confluence",
            'sl_reason': f"Structure-based SL: {sl_pips:.1f} pips",
            'tp_reason': f"Target: {tp_pips:.1f} pips ({rr_ratio:.1f}R)",
            'features': {
                'timeframe': '1h',
                'context_timeframe': '4h', 
                'pattern': pattern,
                'confluence_count': len(confluence_factors),
                'confluence_score': confluence_score
            }
        }
    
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
    
    def _deduplicate_and_score(self, signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate signals and enhance scoring."""
        if not signals:
            return signals
        
        # Group by symbol and direction
        signal_groups = {}
        for signal in signals:
            key = f"{signal['symbol']}_{signal['direction']}"
            if key not in signal_groups:
                signal_groups[key] = []
            signal_groups[key].append(signal)
        
        # Keep best signal from each group
        filtered_signals = []
        for group in signal_groups.values():
            # Sort by confluence score and keep the best
            best_signal = max(group, key=lambda x: x['confluence_score'])
            filtered_signals.append(best_signal)
        
        # Sort by confidence
        filtered_signals.sort(key=lambda x: x['confidence'], reverse=True)
        
        return filtered_signals