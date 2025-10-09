"""
Bid/Ask Aware Outcome Calculator for SCALP Signals
Provides realistic outcome calculations considering actual OANDA bid/ask spreads.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import pytz
from smc_signals.utils.logging import setup_logger

logger = setup_logger(__name__)


class ScalpBidAskCalculator:
    """Calculate realistic scalp outcomes considering bid/ask spreads."""
    
    def __init__(self):
        # Typical OANDA spreads during different sessions (in pips)
        self.typical_spreads = {
            'EURUSD': {'London': 0.5, 'NewYork': 0.7, 'Asian': 1.2, 'Transition': 2.0},
            'GBPUSD': {'London': 0.8, 'NewYork': 1.0, 'Asian': 2.0, 'Transition': 3.0},
            'USDJPY': {'London': 0.7, 'NewYork': 0.9, 'Asian': 1.5, 'Transition': 2.5},
            'USDCHF': {'London': 1.0, 'NewYork': 1.2, 'Asian': 2.5, 'Transition': 4.0},
            'AUDUSD': {'London': 1.2, 'NewYork': 1.5, 'Asian': 2.0, 'Transition': 3.5},
            'USDCAD': {'London': 1.5, 'NewYork': 1.8, 'Asian': 3.0, 'Transition': 5.0},
            'NZDUSD': {'London': 2.0, 'NewYork': 2.5, 'Asian': 4.0, 'Transition': 6.0},
        }
        
        # Session overlap periods with better spreads
        self.session_overlaps = {
            'London_NY': {'start': 13, 'end': 17, 'spread_reduction': 0.8},  # 20% tighter
            'Asian_London': {'start': 7, 'end': 9, 'spread_reduction': 0.9}  # 10% tighter
        }
    
    def calculate_realistic_outcome(self, signal: Dict, market_data: pd.DataFrame) -> Dict:
        """
        Calculate realistic trade outcome considering bid/ask spreads.
        
        Args:
            signal: Enhanced scalp signal dictionary
            market_data: Market price data for realistic simulation
            
        Returns:
            Dictionary with realistic outcome metrics
        """
        try:
            symbol = signal.get('symbol', '').replace('=X', '')
            direction = signal.get('direction', 'LONG')
            entry_price = signal.get('entry_price', 0)
            stop_loss = signal.get('stop_loss', 0)
            take_profit = signal.get('take_profit', 0)
            
            # Get current session and spread
            current_session = self._get_trading_session()
            spread_pips = self._get_realistic_spread(symbol, current_session)
            
            # Calculate pip value
            pip_value = 0.0001 if 'JPY' not in symbol else 0.01
            spread_price = spread_pips * pip_value
            
            # Calculate bid/ask aware entry
            if direction == 'LONG':
                # Buy at ask price (higher)
                realistic_entry = entry_price + (spread_price / 2)
                exit_bid_price = entry_price - (spread_price / 2)  # Sell at bid when closing
            else:
                # Sell at bid price (lower)
                realistic_entry = entry_price - (spread_price / 2)
                exit_ask_price = entry_price + (spread_price / 2)  # Buy at ask when closing
            
            # Simulate realistic fill probability
            fill_probability = self._calculate_fill_probability(signal, spread_pips)
            
            # Calculate slippage impact
            slippage_impact = self._calculate_slippage(signal, market_data, spread_pips)
            
            # Adjust targets for realistic execution
            realistic_sl = stop_loss
            realistic_tp = take_profit
            
            if direction == 'LONG':
                # Account for bid/ask on exit
                realistic_sl = realistic_sl - (spread_price / 2)  # Worse SL due to bid
                realistic_tp = realistic_tp - (spread_price / 2)  # Worse TP due to bid
            else:
                # Account for bid/ask on exit
                realistic_sl = realistic_sl + (spread_price / 2)  # Worse SL due to ask
                realistic_tp = realistic_tp + (spread_price / 2)  # Worse TP due to ask
            
            # Calculate pip differences with realistic values
            if direction == 'LONG':
                sl_pips_realistic = abs(realistic_entry - realistic_sl) / pip_value
                tp_pips_realistic = abs(realistic_tp - realistic_entry) / pip_value
            else:
                sl_pips_realistic = abs(realistic_sl - realistic_entry) / pip_value
                tp_pips_realistic = abs(realistic_entry - realistic_tp) / pip_value
            
            # Calculate cost impact
            spread_cost_percentage = (spread_price / entry_price) * 100
            
            # Determine execution quality
            execution_quality = self._assess_execution_quality(
                signal, spread_pips, fill_probability, slippage_impact
            )
            
            # Build realistic outcome
            realistic_outcome = {
                'symbol': symbol,
                'direction': direction,
                'original_entry': entry_price,
                'realistic_entry': realistic_entry,
                'original_sl': stop_loss,
                'realistic_sl': realistic_sl,
                'original_tp': take_profit,
                'realistic_tp': realistic_tp,
                'spread_pips': round(spread_pips, 1),
                'spread_cost_pct': round(spread_cost_percentage, 3),
                'fill_probability': round(fill_probability, 2),
                'slippage_impact_pips': round(slippage_impact, 1),
                'sl_pips_realistic': round(sl_pips_realistic, 1),
                'tp_pips_realistic': round(tp_pips_realistic, 1),
                'risk_reward_realistic': round(tp_pips_realistic / sl_pips_realistic, 2) if sl_pips_realistic > 0 else 0,
                'execution_quality': execution_quality,
                'session': current_session,
                'bid_ask_adjusted': True,
                'calculation_timestamp': datetime.now().isoformat()
            }
            
            logger.debug(f"Realistic outcome for {symbol}: RR={realistic_outcome['risk_reward_realistic']}, Spread={spread_pips}pips")
            
            return realistic_outcome
            
        except Exception as e:
            logger.error(f"Error calculating realistic outcome: {e}")
            return {}
    
    def _get_trading_session(self) -> str:
        """Get current trading session for spread calculation."""
        try:
            london_tz = pytz.timezone('Europe/London')
            now = datetime.now(london_tz)
            hour = now.hour
            
            # Check for session overlaps first (better spreads)
            if 13 <= hour <= 17:  # London-NY overlap
                return 'London_NY_Overlap'
            elif 7 <= hour <= 9:  # Asian-London overlap
                return 'Asian_London_Overlap'
            elif 8 <= hour <= 16:
                return 'London'
            elif (13 <= hour <= 21) or (hour >= 13):  # Adjust for overlap
                return 'NewYork'
            elif 22 <= hour or hour <= 6:
                return 'Asian'
            else:
                return 'Transition'
                
        except Exception as e:
            logger.error(f"Error getting session: {e}")
            return 'Transition'
    
    def _get_realistic_spread(self, symbol: str, session: str) -> float:
        """Get realistic spread for symbol and session."""
        try:
            # Clean symbol format
            clean_symbol = symbol.replace('=X', '').replace('_X', '')
            
            if clean_symbol not in self.typical_spreads:
                # Default spread for unknown symbols
                return 2.0
            
            symbol_spreads = self.typical_spreads[clean_symbol]
            
            # Handle overlap sessions
            if 'Overlap' in session:
                base_session = 'London' if 'London' in session else 'Asian'
                base_spread = symbol_spreads.get(base_session, 2.0)
                
                if 'London_NY' in session:
                    return base_spread * 0.8  # 20% tighter during overlap
                elif 'Asian_London' in session:
                    return base_spread * 0.9  # 10% tighter during overlap
            
            return symbol_spreads.get(session, symbol_spreads.get('Transition', 2.0))
            
        except Exception as e:
            logger.error(f"Error getting spread for {symbol}: {e}")
            return 2.0
    
    def _calculate_fill_probability(self, signal: Dict, spread_pips: float) -> float:
        """Calculate probability of order being filled at target price."""
        try:
            confidence = signal.get('confidence', 50)
            volatility_ratio = signal.get('volatility_ratio', 1.0)
            sl_pips = signal.get('sl_pips', 10)
            
            # Base fill probability
            base_prob = 0.95  # High for market orders
            
            # Adjust for spread relative to SL
            spread_ratio = spread_pips / sl_pips if sl_pips > 0 else 0.1
            if spread_ratio > 0.3:  # Spread is >30% of SL
                base_prob *= 0.85  # Reduce probability
            elif spread_ratio > 0.5:  # Spread is >50% of SL
                base_prob *= 0.75  # Significantly reduce
            
            # Adjust for volatility
            if volatility_ratio > 1.5:  # High volatility
                base_prob *= 0.90  # Slight reduction due to slippage
            elif volatility_ratio > 2.0:  # Very high volatility
                base_prob *= 0.80  # More reduction
            
            # Adjust for signal confidence
            confidence_factor = confidence / 100
            adjusted_prob = base_prob * (0.7 + 0.3 * confidence_factor)
            
            return min(0.98, max(0.60, adjusted_prob))
            
        except Exception as e:
            logger.error(f"Error calculating fill probability: {e}")
            return 0.85
    
    def _calculate_slippage(self, signal: Dict, market_data: pd.DataFrame, spread_pips: float) -> float:
        """Calculate expected slippage in pips."""
        try:
            volatility_ratio = signal.get('volatility_ratio', 1.0)
            
            # Base slippage (usually minimal with OANDA for small positions)
            base_slippage = spread_pips * 0.1  # 10% of spread
            
            # Adjust for volatility
            if volatility_ratio > 1.5:
                volatility_slippage = spread_pips * 0.2 * (volatility_ratio - 1)
                base_slippage += volatility_slippage
            
            # Adjust for market session (liquidity)
            session = signal.get('session', 'Unknown')
            if session in ['Asian', 'Transition']:
                base_slippage *= 1.5  # Higher slippage in low liquidity
            elif 'Overlap' in session:
                base_slippage *= 0.8  # Lower slippage in high liquidity
            
            return min(base_slippage, spread_pips * 0.5)  # Cap at 50% of spread
            
        except Exception as e:
            logger.error(f"Error calculating slippage: {e}")
            return spread_pips * 0.1
    
    def _assess_execution_quality(self, signal: Dict, spread_pips: float, 
                                 fill_probability: float, slippage_impact: float) -> str:
        """Assess overall execution quality."""
        try:
            sl_pips = signal.get('sl_pips', 10)
            
            # Calculate quality metrics
            spread_impact = spread_pips / sl_pips if sl_pips > 0 else 1
            total_cost = spread_pips + slippage_impact
            cost_ratio = total_cost / sl_pips if sl_pips > 0 else 1
            
            # Determine quality
            if fill_probability > 0.95 and cost_ratio < 0.15:
                return "Excellent"
            elif fill_probability > 0.90 and cost_ratio < 0.25:
                return "Good"
            elif fill_probability > 0.80 and cost_ratio < 0.35:
                return "Fair"
            elif fill_probability > 0.70 and cost_ratio < 0.50:
                return "Poor"
            else:
                return "Very_Poor"
                
        except Exception as e:
            logger.error(f"Error assessing execution quality: {e}")
            return "Unknown"
    
    def get_spread_report(self, symbols: List[str]) -> Dict:
        """Get current spread report for all symbols."""
        try:
            current_session = self._get_trading_session()
            report = {
                'session': current_session,
                'timestamp': datetime.now().isoformat(),
                'spreads': {}
            }
            
            for symbol in symbols:
                clean_symbol = symbol.replace('=X', '').replace('_X', '')
                spread = self._get_realistic_spread(clean_symbol, current_session)
                report['spreads'][symbol] = {
                    'spread_pips': spread,
                    'quality_rating': 'Good' if spread < 1.5 else 'Fair' if spread < 3.0 else 'Poor'
                }
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating spread report: {e}")
            return {}


# Utility function for integration with existing code
def calculate_realistic_scalp_outcome(signal: Dict, market_data: pd.DataFrame) -> Dict:
    """Standalone function for realistic outcome calculation."""
    calculator = ScalpBidAskCalculator()
    return calculator.calculate_realistic_outcome(signal, market_data)


if __name__ == "__main__":
    # Test the calculator
    calculator = ScalpBidAskCalculator()
    
    # Test signal
    test_signal = {
        'symbol': 'EURUSD',
        'direction': 'LONG',
        'entry_price': 1.0850,
        'stop_loss': 1.0838,
        'take_profit': 1.0868,
        'sl_pips': 12,
        'tp_pips': 18,
        'confidence': 75,
        'volatility_ratio': 1.2,
        'session': 'London'
    }
    
    # Mock market data
    import pandas as pd
    mock_data = pd.DataFrame({
        'close': [1.0850, 1.0852, 1.0851],
        'volume': [1000, 1200, 1100]
    })
    
    result = calculator.calculate_realistic_outcome(test_signal, mock_data)
    print("Realistic Outcome Test:")
    for key, value in result.items():
        print(f"  {key}: {value}")
    
    # Test spread report
    test_symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X']
    spread_report = calculator.get_spread_report(test_symbols)
    print(f"\nSpread Report: {spread_report}")