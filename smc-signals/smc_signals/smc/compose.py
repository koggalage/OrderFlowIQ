"""Compose SMC detections into trading setups."""

from dataclasses import dataclass
from typing import Dict, List, Optional

import pandas as pd
from smc_signals.config import get_settings
from smc_signals.smc.bos import BosEvent
from smc_signals.smc.choch import ChochEvent
from smc_signals.smc.fvg import FairValueGap
from smc_signals.smc.liquidity import LiquiditySweep
from smc_signals.smc.ob import OrderBlock
from smc_signals.smc.poi import PointOfInterest
from smc_signals.smc.risk_management import (
    enhanced_long_entry_calculation,
    enhanced_short_entry_calculation,
    enhanced_long_stop_loss,
    enhanced_short_stop_loss,
    enhanced_long_take_profit,
    enhanced_short_take_profit,
    calculate_risk_metrics
)
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class SmcSetup:
    """SMC Trading Setup."""
    
    index: int
    symbol: str
    direction: str  # 'LONG' or 'SHORT'
    setup_type: str  # Type of SMC setup
    entry_price: float
    stop_loss: float
    take_profit: float
    risk_reward: float
    
    # Supporting evidence
    bos_events: List[BosEvent]
    choch_events: List[ChochEvent]
    order_blocks: List[OrderBlock]
    liquidity_sweeps: List[LiquiditySweep]
    fair_value_gaps: List[FairValueGap]
    points_of_interest: List[PointOfInterest]
    
    # Setup confidence factors
    confluence_score: float
    setup_strength: float
    
    # Context
    session: str
    round_number_proximity: float
    market_structure: str
    
    # Enhanced risk metrics (with defaults)
    sl_pips: float = 0.0
    tp_pips: float = 0.0
    breakeven_win_rate: float = 0.5
    risk_percentage: float = 0.0
    reward_percentage: float = 0.0
    
    # Entry and SL/TP reasoning (with defaults)
    entry_reason: str = ""
    sl_reason: str = ""
    tp_reason: str = ""
    
    # Supporting evidence
    bos_events: List[BosEvent]
    choch_events: List[ChochEvent]
    order_blocks: List[OrderBlock]
    liquidity_sweeps: List[LiquiditySweep]
    fair_value_gaps: List[FairValueGap]
    points_of_interest: List[PointOfInterest]
    
    # Setup confidence factors
    confluence_score: float
    setup_strength: float
    
    # Context
    session: str
    round_number_proximity: float
    market_structure: str


def build_setups(
    df: pd.DataFrame,
    symbol: str,
    bos_events: List[BosEvent],
    choch_events: List[ChochEvent],
    order_blocks: List[OrderBlock],
    liquidity_sweeps: List[LiquiditySweep],
    fair_value_gaps: List[FairValueGap],
    points_of_interest: List[PointOfInterest],
    lookback_bars: int = 50
) -> List[SmcSetup]:
    """Build SMC setups from detected patterns.
    
    Args:
        df: OHLCV DataFrame with all features
        symbol: Trading symbol
        bos_events: List of BOS events
        choch_events: List of CHoCH events
        order_blocks: List of order blocks
        liquidity_sweeps: List of liquidity sweeps
        fair_value_gaps: List of fair value gaps
        points_of_interest: List of POIs
        lookback_bars: Bars to look back for pattern confirmation
        
    Returns:
        List of SMC setups
    """
    setups = []
    settings = get_settings()
    
    # Process each recent bar for setup opportunities
    start_idx = max(lookback_bars, len(df) - 200)  # Last 200 bars or from lookback
    
    for i in range(start_idx, len(df)):
        # Check for long setups
        long_setup = check_long_setup(
            df, symbol, i, bos_events, choch_events, order_blocks,
            liquidity_sweeps, fair_value_gaps, points_of_interest, lookback_bars
        )
        
        if long_setup:
            setups.append(long_setup)
            logger.debug(f"Found LONG setup at index {i}")
        
        # Check for short setups
        short_setup = check_short_setup(
            df, symbol, i, bos_events, choch_events, order_blocks,
            liquidity_sweeps, fair_value_gaps, points_of_interest, lookback_bars
        )
        
        if short_setup:
            setups.append(short_setup)
            logger.debug(f"Found SHORT setup at index {i}")
    
    logger.info(f"Built {len(setups)} SMC setups for {symbol}")
    return setups


def check_long_setup(
    df: pd.DataFrame,
    symbol: str,
    current_idx: int,
    bos_events: List[BosEvent],
    choch_events: List[ChochEvent],
    order_blocks: List[OrderBlock],
    liquidity_sweeps: List[LiquiditySweep],
    fair_value_gaps: List[FairValueGap],
    points_of_interest: List[PointOfInterest],
    lookback_bars: int
) -> Optional[SmcSetup]:
    """Check for long (bullish) setup at current index.
    
    Long Setup Rules:
    1. Recent liquidity sweep below lows OR bullish CHoCH
    2. Bullish BOS confirmation
    3. Valid bullish order block
    4. Price returning to OB area
    5. Entry with proper risk management
    """
    settings = get_settings()
    current_bar = df.iloc[current_idx]
    current_price = current_bar["close"]
    atr = current_bar.get("atr", 0.001)
    
    min_idx = max(0, current_idx - lookback_bars)
    
    # 1. Check for liquidity sweep or CHoCH
    recent_sweeps = [s for s in liquidity_sweeps 
                    if min_idx <= s.index < current_idx and s.direction == "BULLISH"]
    recent_choch = [c for c in choch_events 
                   if min_idx <= c.index < current_idx and c.direction == "BULLISH"]
    
    if not recent_sweeps and not recent_choch:
        return None
    
    # 2. Check for bullish BOS
    recent_bos = [b for b in bos_events 
                 if min_idx <= b.index < current_idx and b.direction == "BULLISH"]
    
    if not recent_bos:
        return None
    
    # Get most recent bullish BOS
    latest_bos = max(recent_bos, key=lambda x: x.index)
    
    # 3. Find valid bullish order blocks
    valid_obs = []
    for ob in order_blocks:
        if (ob.direction == "BULLISH" and 
            not ob.mitigated and
            min_idx <= ob.index < current_idx and
            ob.index <= latest_bos.index):  # OB should be before or at BOS
            valid_obs.append(ob)
    
    if not valid_obs:
        return None
    
    # Find the most relevant OB (highest strength, closest to current price)
    ob_scores = []
    for ob in valid_obs:
        ob_center = (ob.top + ob.bottom) / 2
        distance = abs(current_price - ob_center)
        
        # Score based on strength and proximity
        score = ob.strength * (1.0 / (1.0 + distance / atr))
        ob_scores.append((score, ob))
    
    best_ob = max(ob_scores, key=lambda x: x[0])[1]
    
    # 4. Check if price is in or near the OB
    ob_tolerance = atr * 0.5  # Allow some tolerance
    if not (best_ob.bottom - ob_tolerance <= current_price <= best_ob.top + ob_tolerance):
        return None
    
    # 5. Calculate entry, SL, and TP using enhanced risk management
    entry_price, entry_reason = enhanced_long_entry_calculation(
        current_price, best_ob, symbol, atr
    )
    
    # Calculate confluence score first (needed for SL calculation)
    confluence_score = calculate_setup_confluence(
        df, current_idx, "LONG", recent_sweeps, recent_choch, 
        recent_bos, [best_ob], fair_value_gaps, points_of_interest
    )
    
    stop_loss, sl_pips, sl_reason = enhanced_long_stop_loss(
        entry_price, best_ob, symbol, atr, recent_sweeps, confluence_score
    )
    
    take_profit, tp_pips, risk_reward, tp_reason = enhanced_long_take_profit(
        entry_price, stop_loss, symbol, order_blocks, recent_bos, current_idx
    )
    
    if take_profit <= entry_price or risk_reward < 1.0:
        return None  # Invalid TP or poor R:R
    
    # Calculate comprehensive risk metrics
    risk_metrics = calculate_risk_metrics(entry_price, stop_loss, take_profit, symbol)
    
    setup_strength = calculate_setup_strength(
        recent_sweeps, recent_choch, recent_bos, [best_ob]
    )
    
    # Get context
    session = get_current_session(df, current_idx)
    round_proximity = get_round_number_proximity(current_price)
    market_structure = current_bar.get("market_structure_trend", "NEUTRAL")
    
    return SmcSetup(
        index=current_idx,
        symbol=symbol,
        direction="LONG",
        setup_type="BOS_OB_RETURN",
        entry_price=entry_price,
        stop_loss=stop_loss,
        take_profit=take_profit,
        risk_reward=risk_reward,
        sl_pips=risk_metrics['sl_pips'],
        tp_pips=risk_metrics['tp_pips'],
        breakeven_win_rate=risk_metrics['breakeven_win_rate'],
        risk_percentage=risk_metrics['risk_percentage'],
        reward_percentage=risk_metrics['reward_percentage'],
        entry_reason=entry_reason,
        sl_reason=sl_reason,
        tp_reason=tp_reason,
        bos_events=recent_bos,
        choch_events=recent_choch,
        order_blocks=[best_ob],
        liquidity_sweeps=recent_sweeps,
        fair_value_gaps=[],  # Will be filled if relevant
        points_of_interest=[],  # Will be filled if relevant
        confluence_score=confluence_score,
        setup_strength=setup_strength,
        session=session,
        round_number_proximity=round_proximity,
        market_structure=market_structure
    )


def check_short_setup(
    df: pd.DataFrame,
    symbol: str,
    current_idx: int,
    bos_events: List[BosEvent],
    choch_events: List[ChochEvent],
    order_blocks: List[OrderBlock],
    liquidity_sweeps: List[LiquiditySweep],
    fair_value_gaps: List[FairValueGap],
    points_of_interest: List[PointOfInterest],
    lookback_bars: int
) -> Optional[SmcSetup]:
    """Check for short (bearish) setup at current index.
    
    Short Setup Rules (mirror of long):
    1. Recent liquidity sweep above highs OR bearish CHoCH
    2. Bearish BOS confirmation
    3. Valid bearish order block
    4. Price returning to OB area
    5. Entry with proper risk management
    """
    settings = get_settings()
    current_bar = df.iloc[current_idx]
    current_price = current_bar["close"]
    atr = current_bar.get("atr", 0.001)
    
    min_idx = max(0, current_idx - lookback_bars)
    
    # 1. Check for liquidity sweep or CHoCH
    recent_sweeps = [s for s in liquidity_sweeps 
                    if min_idx <= s.index < current_idx and s.direction == "BEARISH"]
    recent_choch = [c for c in choch_events 
                   if min_idx <= c.index < current_idx and c.direction == "BEARISH"]
    
    if not recent_sweeps and not recent_choch:
        return None
    
    # 2. Check for bearish BOS
    recent_bos = [b for b in bos_events 
                 if min_idx <= b.index < current_idx and b.direction == "BEARISH"]
    
    if not recent_bos:
        return None
    
    # Get most recent bearish BOS
    latest_bos = max(recent_bos, key=lambda x: x.index)
    
    # 3. Find valid bearish order blocks
    valid_obs = []
    for ob in order_blocks:
        if (ob.direction == "BEARISH" and 
            not ob.mitigated and
            min_idx <= ob.index < current_idx and
            ob.index <= latest_bos.index):  # OB should be before or at BOS
            valid_obs.append(ob)
    
    if not valid_obs:
        return None
    
    # Find the most relevant OB
    ob_scores = []
    for ob in valid_obs:
        ob_center = (ob.top + ob.bottom) / 2
        distance = abs(current_price - ob_center)
        
        score = ob.strength * (1.0 / (1.0 + distance / atr))
        ob_scores.append((score, ob))
    
    best_ob = max(ob_scores, key=lambda x: x[0])[1]
    
    # 4. Check if price is in or near the OB
    ob_tolerance = atr * 0.5
    if not (best_ob.bottom - ob_tolerance <= current_price <= best_ob.top + ob_tolerance):
        return None
    
    # 5. Calculate entry, SL, and TP using enhanced risk management
    entry_price, entry_reason = enhanced_short_entry_calculation(
        current_price, best_ob, symbol, atr
    )
    
    # Calculate confluence score first (needed for SL calculation)
    confluence_score = calculate_setup_confluence(
        df, current_idx, "SHORT", recent_sweeps, recent_choch, 
        recent_bos, [best_ob], fair_value_gaps, points_of_interest
    )
    
    stop_loss, sl_pips, sl_reason = enhanced_short_stop_loss(
        entry_price, best_ob, symbol, atr, recent_sweeps, confluence_score
    )
    
    take_profit, tp_pips, risk_reward, tp_reason = enhanced_short_take_profit(
        entry_price, stop_loss, symbol, order_blocks, recent_bos, current_idx
    )
    
    if take_profit >= entry_price or risk_reward < 1.0:
        return None  # Invalid TP or poor R:R
    
    # Calculate comprehensive risk metrics
    risk_metrics = calculate_risk_metrics(entry_price, stop_loss, take_profit, symbol)
    
    setup_strength = calculate_setup_strength(
        recent_sweeps, recent_choch, recent_bos, [best_ob]
    )
    
    # Get context
    session = get_current_session(df, current_idx)
    round_proximity = get_round_number_proximity(current_price)
    market_structure = current_bar.get("market_structure_trend", "NEUTRAL")
    
    return SmcSetup(
        index=current_idx,
        symbol=symbol,
        direction="SHORT",
        setup_type="BOS_OB_RETURN",
        entry_price=entry_price,
        stop_loss=stop_loss,
        take_profit=take_profit,
        risk_reward=risk_reward,
        sl_pips=risk_metrics['sl_pips'],
        tp_pips=risk_metrics['tp_pips'],
        breakeven_win_rate=risk_metrics['breakeven_win_rate'],
        risk_percentage=risk_metrics['risk_percentage'],
        reward_percentage=risk_metrics['reward_percentage'],
        entry_reason=entry_reason,
        sl_reason=sl_reason,
        tp_reason=tp_reason,
        bos_events=recent_bos,
        choch_events=recent_choch,
        order_blocks=[best_ob],
        liquidity_sweeps=recent_sweeps,
        fair_value_gaps=[],
        points_of_interest=[],
        confluence_score=confluence_score,
        setup_strength=setup_strength,
        session=session,
        round_number_proximity=round_proximity,
        market_structure=market_structure
    )


def calculate_long_entry(current_price: float, ob: OrderBlock) -> float:
    """Calculate long entry price."""
    # Enter at OB midpoint or current price if already in OB
    ob_mid = (ob.top + ob.bottom) / 2
    
    if ob.bottom <= current_price <= ob.top:
        return current_price
    else:
        return ob_mid


def calculate_long_stop_loss(ob: OrderBlock, atr: float, atr_mult: float) -> float:
    """Calculate long stop loss."""
    return ob.bottom - (atr * atr_mult)


def calculate_short_entry(current_price: float, ob: OrderBlock) -> float:
    """Calculate short entry price."""
    ob_mid = (ob.top + ob.bottom) / 2
    
    if ob.bottom <= current_price <= ob.top:
        return current_price
    else:
        return ob_mid


def calculate_short_stop_loss(ob: OrderBlock, atr: float, atr_mult: float) -> float:
    """Calculate short stop loss."""
    return ob.top + (atr * atr_mult)


def calculate_long_take_profit(
    entry: float,
    stop_loss: float,
    order_blocks: List[OrderBlock],
    current_idx: int,
    rr_targets: List[float]
) -> float:
    """Calculate long take profit."""
    risk = entry - stop_loss
    
    # Try each RR target, pick the most conservative (achievable)
    for rr in sorted(rr_targets):
        potential_tp = entry + (risk * rr)
        
        # Check if there's opposing OB blocking the path
        blocking_ob = find_opposing_ob(
            order_blocks, current_idx, potential_tp, "SHORT"
        )
        
        if blocking_ob is None:
            return potential_tp
        else:
            # Adjust TP to just before the blocking OB
            adjusted_tp = blocking_ob.bottom * 0.999  # Small buffer
            if adjusted_tp > entry:
                return adjusted_tp
    
    # Fallback to minimum RR
    return entry + (risk * min(rr_targets))


def calculate_short_take_profit(
    entry: float,
    stop_loss: float,
    order_blocks: List[OrderBlock],
    current_idx: int,
    rr_targets: List[float]
) -> float:
    """Calculate short take profit."""
    risk = stop_loss - entry
    
    for rr in sorted(rr_targets):
        potential_tp = entry - (risk * rr)
        
        # Check for blocking bullish OB
        blocking_ob = find_opposing_ob(
            order_blocks, current_idx, potential_tp, "LONG"
        )
        
        if blocking_ob is None:
            return potential_tp
        else:
            # Adjust TP to just above the blocking OB
            adjusted_tp = blocking_ob.top * 1.001
            if adjusted_tp < entry:
                return adjusted_tp
    
    # Fallback
    return entry - (risk * min(rr_targets))


def find_opposing_ob(
    order_blocks: List[OrderBlock],
    current_idx: int,
    target_price: float,
    ob_direction: str
) -> Optional[OrderBlock]:
    """Find opposing order block that might block price movement."""
    for ob in order_blocks:
        if (ob.direction == ob_direction and 
            not ob.mitigated and
            ob.index < current_idx):
            
            if ob_direction == "SHORT":  # Looking for bearish OB above target
                if ob.bottom <= target_price <= ob.top:
                    return ob
            else:  # Looking for bullish OB below target
                if ob.bottom <= target_price <= ob.top:
                    return ob
    
    return None


def calculate_setup_confluence(
    df: pd.DataFrame,
    current_idx: int,
    direction: str,
    sweeps: List[LiquiditySweep],
    choch: List[ChochEvent],
    bos: List[BosEvent],
    obs: List[OrderBlock],
    fvgs: List[FairValueGap],
    pois: List[PointOfInterest]
) -> float:
    """Calculate setup confluence score."""
    score = 0.0
    max_score = 6.0
    
    # 1. Liquidity sweep presence
    if sweeps:
        score += 1.0
    
    # 2. CHoCH confirmation
    if choch:
        avg_strength = sum(c.confirmation_strength for c in choch) / len(choch)
        score += avg_strength
    
    # 3. BOS strength
    if bos:
        score += 1.0
    
    # 4. Order block quality
    if obs:
        avg_ob_strength = sum(ob.strength for ob in obs) / len(obs)
        score += avg_ob_strength
    
    # 5. Session alignment
    current_bar = df.iloc[current_idx]
    if current_bar.get("session_asia", 0) or current_bar.get("session_london", 0):
        score += 0.5
    
    # 6. Technical alignment (EMAs, etc.)
    if "ema_12" in df.columns and "ema_26" in df.columns:
        ema_12 = current_bar["ema_12"]
        ema_26 = current_bar["ema_26"]
        
        if direction == "LONG" and ema_12 > ema_26:
            score += 0.5
        elif direction == "SHORT" and ema_12 < ema_26:
            score += 0.5
    
    return min(1.0, score / max_score)


def calculate_setup_strength(
    sweeps: List[LiquiditySweep],
    choch: List[ChochEvent],
    bos: List[BosEvent],
    obs: List[OrderBlock]
) -> float:
    """Calculate overall setup strength."""
    strength = 0.0
    
    # Base strength from pattern presence
    if sweeps:
        strength += 0.3
    if choch:
        strength += 0.3
    if bos:
        strength += 0.2
    if obs:
        strength += 0.2
    
    # Bonus for quality
    if obs:
        avg_ob_strength = sum(ob.strength for ob in obs) / len(obs)
        strength *= (0.5 + avg_ob_strength)
    
    return min(1.0, strength)


def get_current_session(df: pd.DataFrame, idx: int) -> str:
    """Get current trading session."""
    bar = df.iloc[idx]
    
    if bar.get("session_asia", 0):
        return "ASIA"
    elif bar.get("session_london", 0):
        return "LONDON"
    elif bar.get("session_ny", 0):
        return "NY"
    else:
        return "OTHER"


def get_round_number_proximity(price: float) -> float:
    """Get proximity to round numbers (0.0 to 1.0)."""
    price_str = f"{price:.5f}"
    if "." in price_str:
        decimal_part = price_str.split(".")[1]
        if len(decimal_part) >= 3:
            last_digits = int(decimal_part[2:5])
            
            # Check proximity to 000, 500
            for target in [0, 500]:
                distance = abs(last_digits - target)
                if distance <= 50:  # Within 50 pips
                    return 1.0 - (distance / 50.0)
    
    return 0.0


def filter_setups_by_quality(
    setups: List[SmcSetup],
    min_confluence: float = 0.4,
    min_strength: float = 0.3,
    min_rr: float = 1.2
) -> List[SmcSetup]:
    """Filter setups by quality criteria."""
    filtered = []
    
    for setup in setups:
        if (setup.confluence_score >= min_confluence and
            setup.setup_strength >= min_strength and
            setup.risk_reward >= min_rr):
            filtered.append(setup)
    
    logger.info(f"Filtered {len(setups)} setups to {len(filtered)} high-quality ones")
    return filtered