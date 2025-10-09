"""Enhanced risk management for SMC signals with pip calculations and better SL/TP logic."""

from typing import Dict, List, Optional, Tuple
import pandas as pd
from smc_signals.smc.ob import OrderBlock
from smc_signals.smc.bos import BosEvent
from smc_signals.smc.choch import ChochEvent
from smc_signals.smc.liquidity import LiquiditySweep
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)

# Pip values for different currency pairs
PIP_VALUES = {
    # Major FX pairs (4th decimal place)
    'EURUSD': 0.0001,
    'GBPUSD': 0.0001,
    'AUDUSD': 0.0001,
    'NZDUSD': 0.0001,
    'USDCAD': 0.0001,
    'USDCHF': 0.0001,
    
    # JPY pairs (2nd decimal place)
    'USDJPY': 0.01,
    'EURJPY': 0.01,
    'GBPJPY': 0.01,
    'AUDJPY': 0.01,
    'NZDJPY': 0.01,
    'CADJPY': 0.01,
    'CHFJPY': 0.01,
    
    # Gold (1st decimal place)
    'XAUUSD': 0.1,
    'GC=F': 0.1,
    'GC_F': 0.1,
    
    # Silver (2nd decimal place)
    'XAGUSD': 0.01,
    'SI=F': 0.01,
    
    # Oil (2nd decimal place)
    'USOIL': 0.01,
    'CL=F': 0.01,
}

def get_pip_value(symbol: str) -> float:
    """Get pip value for a trading symbol."""
    # Clean symbol name
    clean_symbol = symbol.upper().replace('_', '').replace('-', '')
    
    # Direct lookup
    if clean_symbol in PIP_VALUES:
        return PIP_VALUES[clean_symbol]
    
    # Pattern matching for different naming conventions
    if 'JPY' in clean_symbol:
        return 0.01
    elif any(x in clean_symbol for x in ['XAU', 'GC', 'GOLD']):
        return 0.1
    elif any(x in clean_symbol for x in ['XAG', 'SI', 'SILVER']):
        return 0.01
    elif any(x in clean_symbol for x in ['OIL', 'CL', 'WTI']):
        return 0.01
    else:
        # Default to major FX pair
        return 0.0001

def calculate_pips(symbol: str, price1: float, price2: float) -> float:
    """Calculate pip difference between two prices."""
    pip_value = get_pip_value(symbol)
    return abs(price1 - price2) / pip_value

def enhanced_long_entry_calculation(
    current_price: float,
    ob: OrderBlock,
    symbol: str,
    atr: float
) -> Tuple[float, str]:
    """Enhanced long entry calculation with multiple strategies."""
    pip_value = get_pip_value(symbol)
    
    # Strategy 1: Order Block Bounce Entry
    if ob.bottom <= current_price <= ob.top:
        # Already in OB, enter at current price
        entry_price = current_price
        entry_reason = "Current price within OB"
    else:
        # Wait for pullback to OB
        # Enter at 70% of OB (closer to top for longs)
        ob_range = ob.top - ob.bottom
        entry_price = ob.bottom + (ob_range * 0.7)
        entry_reason = "70% OB level entry"
    
    return entry_price, entry_reason

def enhanced_short_entry_calculation(
    current_price: float,
    ob: OrderBlock,
    symbol: str,
    atr: float
) -> Tuple[float, str]:
    """Enhanced short entry calculation with multiple strategies."""
    pip_value = get_pip_value(symbol)
    
    # Strategy 1: Order Block Bounce Entry
    if ob.bottom <= current_price <= ob.top:
        # Already in OB, enter at current price
        entry_price = current_price
        entry_reason = "Current price within OB"
    else:
        # Wait for pullback to OB
        # Enter at 30% of OB (closer to bottom for shorts)
        ob_range = ob.top - ob.bottom
        entry_price = ob.bottom + (ob_range * 0.3)
        entry_reason = "30% OB level entry"
    
    return entry_price, entry_reason

def enhanced_long_stop_loss(
    entry_price: float,
    ob: OrderBlock,
    symbol: str,
    atr: float,
    recent_sweeps: List[LiquiditySweep],
    confluence_score: float
) -> Tuple[float, float, str]:
    """Enhanced long stop loss with multiple protection levels."""
    pip_value = get_pip_value(symbol)
    
    # Base SL below OB with ATR buffer
    base_sl = ob.bottom - (atr * 0.5)
    
    # Adjust based on confluence
    if confluence_score > 0.8:
        # High confluence - tighter SL
        atr_mult = 0.3
    elif confluence_score > 0.6:
        # Medium confluence - normal SL
        atr_mult = 0.5
    else:
        # Low confluence - wider SL
        atr_mult = 0.8
    
    # Check for recent liquidity sweeps
    if recent_sweeps:
        recent_sweep = max(recent_sweeps, key=lambda x: x.index)
        sweep_level = recent_sweep.swept_low
        # Place SL below swept low with buffer
        sweep_sl = sweep_level - (atr * 0.3)
        base_sl = min(base_sl, sweep_sl)
    
    stop_loss = ob.bottom - (atr * atr_mult)
    
    # Calculate pip distance
    sl_pips = calculate_pips(symbol, entry_price, stop_loss)
    
    # Ensure minimum and maximum pip distances (increased for better SL breathing room)
    min_pips = 25 if 'JPY' not in symbol else 15  # Increased from 10/5 to 25/15
    max_pips = 150 if 'JPY' not in symbol else 75  # Increased from 100/50 to 150/75
    
    if sl_pips < min_pips:
        stop_loss = entry_price - (min_pips * pip_value)
        sl_reason = f"Adjusted to minimum {min_pips} pips"
    elif sl_pips > max_pips:
        stop_loss = entry_price - (max_pips * pip_value)
        sl_reason = f"Adjusted to maximum {max_pips} pips"
    else:
        sl_reason = f"OB-based SL ({atr_mult:.1f}x ATR)"
    
    final_sl_pips = calculate_pips(symbol, entry_price, stop_loss)
    
    return stop_loss, final_sl_pips, sl_reason

def enhanced_short_stop_loss(
    entry_price: float,
    ob: OrderBlock,
    symbol: str,
    atr: float,
    recent_sweeps: List[LiquiditySweep],
    confluence_score: float
) -> Tuple[float, float, str]:
    """Enhanced short stop loss with multiple protection levels."""
    pip_value = get_pip_value(symbol)
    
    # Base SL above OB with ATR buffer
    base_sl = ob.top + (atr * 0.5)
    
    # Adjust based on confluence
    if confluence_score > 0.8:
        atr_mult = 0.3
    elif confluence_score > 0.6:
        atr_mult = 0.5
    else:
        atr_mult = 0.8
    
    # Check for recent liquidity sweeps
    if recent_sweeps:
        recent_sweep = max(recent_sweeps, key=lambda x: x.index)
        sweep_level = recent_sweep.swept_high
        sweep_sl = sweep_level + (atr * 0.3)
        base_sl = max(base_sl, sweep_sl)
    
    stop_loss = ob.top + (atr * atr_mult)
    
    # Calculate pip distance
    sl_pips = calculate_pips(symbol, entry_price, stop_loss)
    
    # Ensure minimum and maximum pip distances (increased for better SL breathing room)
    min_pips = 25 if 'JPY' not in symbol else 15  # Increased from 10/5 to 25/15
    max_pips = 150 if 'JPY' not in symbol else 75  # Increased from 100/50 to 150/75
    
    if sl_pips < min_pips:
        stop_loss = entry_price + (min_pips * pip_value)
        sl_reason = f"Adjusted to minimum {min_pips} pips"
    elif sl_pips > max_pips:
        stop_loss = entry_price + (max_pips * pip_value)
        sl_reason = f"Adjusted to maximum {max_pips} pips"
    else:
        sl_reason = f"OB-based SL ({atr_mult:.1f}x ATR)"
    
    final_sl_pips = calculate_pips(symbol, entry_price, stop_loss)
    
    return stop_loss, final_sl_pips, sl_reason

def enhanced_long_take_profit(
    entry_price: float,
    stop_loss: float,
    symbol: str,
    order_blocks: List[OrderBlock],
    bos_events: List[BosEvent],
    current_idx: int,
    target_rr_ratios: List[float] = [1.5, 2.0, 3.0]
) -> Tuple[float, float, float, str]:
    """Enhanced long take profit with multiple targets and resistance analysis."""
    pip_value = get_pip_value(symbol)
    risk_pips = calculate_pips(symbol, entry_price, stop_loss)
    
    # Analyze potential resistance levels
    resistance_levels = []
    
    # 1. Previous order block highs (bearish OBs)
    for ob in order_blocks:
        if (ob.direction == "BEARISH" and 
            not ob.mitigated and 
            ob.top > entry_price and
            current_idx - ob.index < 200):  # Recent OBs
            resistance_levels.append(ob.top)
    
    # 2. Previous BOS levels
    for bos in bos_events:
        if (bos.direction == "BEARISH" and 
            bos.break_level > entry_price and
            current_idx - bos.index < 100):
            resistance_levels.append(bos.break_level)
    
    # 3. Round numbers (psychological levels)
    round_levels = get_round_number_levels(entry_price, symbol, direction="up")
    resistance_levels.extend(round_levels)
    
    # Sort resistance levels
    resistance_levels = sorted([r for r in resistance_levels if r > entry_price])
    
    # Calculate optimal TP based on risk-reward and resistance
    best_tp = None
    best_rr = 0
    tp_reason = ""
    
    for target_rr in target_rr_ratios:
        potential_tp = entry_price + (risk_pips * pip_value * target_rr)
        
        # Check if potential TP hits resistance
        blocked = False
        for resistance in resistance_levels:
            if resistance < potential_tp and resistance > entry_price:
                # Place TP just before resistance
                adjusted_tp = resistance - (2 * pip_value)  # 2 pip buffer
                if adjusted_tp > entry_price:
                    potential_tp = adjusted_tp
                    tp_reason = f"Adjusted for resistance at {resistance:.4f}"
                else:
                    blocked = True
                break
        
        if not blocked and potential_tp > entry_price:
            best_tp = potential_tp
            actual_rr = calculate_pips(symbol, entry_price, best_tp) / risk_pips
            best_rr = actual_rr
            if not tp_reason:
                tp_reason = f"Target R:R {target_rr:.1f}"
            break
    
    # Fallback to minimum viable TP
    if best_tp is None:
        best_tp = entry_price + (risk_pips * pip_value * 1.0)  # 1:1 minimum
        best_rr = 1.0
        tp_reason = "Minimum 1:1 R:R"
    
    tp_pips = calculate_pips(symbol, entry_price, best_tp)
    
    return best_tp, tp_pips, best_rr, tp_reason

def enhanced_short_take_profit(
    entry_price: float,
    stop_loss: float,
    symbol: str,
    order_blocks: List[OrderBlock],
    bos_events: List[BosEvent],
    current_idx: int,
    target_rr_ratios: List[float] = [1.5, 2.0, 3.0]
) -> Tuple[float, float, float, str]:
    """Enhanced short take profit with multiple targets and support analysis."""
    pip_value = get_pip_value(symbol)
    risk_pips = calculate_pips(symbol, entry_price, stop_loss)
    
    # Analyze potential support levels
    support_levels = []
    
    # 1. Previous order block lows (bullish OBs)
    for ob in order_blocks:
        if (ob.direction == "BULLISH" and 
            not ob.mitigated and 
            ob.bottom < entry_price and
            current_idx - ob.index < 200):
            support_levels.append(ob.bottom)
    
    # 2. Previous BOS levels
    for bos in bos_events:
        if (bos.direction == "BULLISH" and 
            bos.break_level < entry_price and
            current_idx - bos.index < 100):
            support_levels.append(bos.break_level)
    
    # 3. Round numbers
    round_levels = get_round_number_levels(entry_price, symbol, direction="down")
    support_levels.extend(round_levels)
    
    # Sort support levels
    support_levels = sorted([s for s in support_levels if s < entry_price], reverse=True)
    
    # Calculate optimal TP
    best_tp = None
    best_rr = 0
    tp_reason = ""
    
    for target_rr in target_rr_ratios:
        potential_tp = entry_price - (risk_pips * pip_value * target_rr)
        
        # Check if potential TP hits support
        blocked = False
        for support in support_levels:
            if support > potential_tp and support < entry_price:
                # Place TP just above support
                adjusted_tp = support + (2 * pip_value)  # 2 pip buffer
                if adjusted_tp < entry_price:
                    potential_tp = adjusted_tp
                    tp_reason = f"Adjusted for support at {support:.4f}"
                else:
                    blocked = True
                break
        
        if not blocked and potential_tp < entry_price:
            best_tp = potential_tp
            actual_rr = calculate_pips(symbol, entry_price, best_tp) / risk_pips
            best_rr = actual_rr
            if not tp_reason:
                tp_reason = f"Target R:R {target_rr:.1f}"
            break
    
    # Fallback
    if best_tp is None:
        best_tp = entry_price - (risk_pips * pip_value * 1.0)
        best_rr = 1.0
        tp_reason = "Minimum 1:1 R:R"
    
    tp_pips = calculate_pips(symbol, entry_price, best_tp)
    
    return best_tp, tp_pips, best_rr, tp_reason

def get_round_number_levels(price: float, symbol: str, direction: str) -> List[float]:
    """Get nearby round number levels."""
    levels = []
    
    if 'JPY' in symbol:
        # JPY pairs: round to 50 pip levels
        base = int(price)
        for offset in [0.00, 0.50, 1.00]:
            level = base + offset
            if direction == "up" and level > price:
                levels.append(level)
            elif direction == "down" and level < price:
                levels.append(level)
    else:
        # Other pairs: round to 100 pip levels
        if price >= 1.0:
            # Major FX pairs
            base = int(price * 100) / 100  # Round to nearest cent
            for offset in [0.00, 0.005, 0.01, 0.015, 0.02]:
                level = base + offset
                if direction == "up" and level > price:
                    levels.append(level)
                elif direction == "down" and level < price:
                    levels.append(level)
        else:
            # Smaller values
            base = int(price * 1000) / 1000
            for offset in [0.000, 0.001, 0.002, 0.005]:
                level = base + offset
                if direction == "up" and level > price:
                    levels.append(level)
                elif direction == "down" and level < price:
                    levels.append(level)
    
    return levels[:3]  # Return max 3 levels

def calculate_risk_metrics(
    entry_price: float,
    stop_loss: float,
    take_profit: float,
    symbol: str
) -> Dict[str, float]:
    """Calculate comprehensive risk metrics."""
    pip_value = get_pip_value(symbol)
    
    # Basic calculations
    sl_pips = calculate_pips(symbol, entry_price, stop_loss)
    tp_pips = calculate_pips(symbol, entry_price, take_profit)
    
    # Risk-reward ratio
    risk_reward = tp_pips / sl_pips if sl_pips > 0 else 0
    
    # Win rate needed to break even
    breakeven_win_rate = 1 / (1 + risk_reward) if risk_reward > 0 else 1.0
    
    # Risk percentage of entry price
    risk_percentage = (sl_pips * pip_value / entry_price) * 100
    
    # Reward percentage of entry price
    reward_percentage = (tp_pips * pip_value / entry_price) * 100
    
    return {
        'sl_pips': sl_pips,
        'tp_pips': tp_pips,
        'risk_reward_ratio': risk_reward,
        'breakeven_win_rate': breakeven_win_rate,
        'risk_percentage': risk_percentage,
        'reward_percentage': reward_percentage,
        'pip_value': pip_value
    }