"""OANDA Trading Client for executing live trades with proper risk management."""

import os
import requests
import json
import time
from datetime import datetime
from typing import Optional, Dict, Any, Tuple, List
import pytz
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


class OandaTradingClient:
    """OANDA Trading API client for executing live trades."""
    
    def __init__(self, account_id: str = None, api_key: str = None, base_url: str = None):
        """Initialize OANDA trading client."""
        # Import config here to avoid circular imports
        from smc_signals.config import get_settings
        config = get_settings()
        
        # Use provided parameters first, then config, then environment variables
        self.api_key = (api_key or 
                       getattr(config, 'oanda_api_key', '') or
                       os.environ.get('OANDA_API_KEY', '') or 
                       os.environ.get('SMC_OANDA_API_KEY', ''))
        
        self.base_url = (base_url or 
                        getattr(config, 'oanda_base_url', '') or
                        os.environ.get('OANDA_BASE_URL', '') or 
                        os.environ.get('SMC_OANDA_BASE_URL', 'https://api-fxpractice.oanda.com'))
        
        self.account_id = (account_id or 
                          getattr(config, 'oanda_account_id', '') or
                          os.environ.get('OANDA_ACCOUNT_ID', '') or 
                          os.environ.get('SMC_OANDA_ACCOUNT_ID', ''))
        
        if not self.api_key or not self.account_id:
            logger.error(f"OANDA credentials missing - API Key: {'SET' if self.api_key else 'NOT SET'}, Account ID: {'SET' if self.account_id else 'NOT SET'}")
            raise ValueError("OANDA API key and Account ID must be provided")
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # Symbol mapping: Yahoo -> OANDA
        self.symbol_map = {
            'EURUSD=X': 'EUR_USD',
            'GBPUSD=X': 'GBP_USD', 
            'USDJPY=X': 'USD_JPY',
            'USDCHF=X': 'USD_CHF',
            'AUDUSD=X': 'AUD_USD',
            'USDCAD=X': 'USD_CAD',
            'NZDUSD=X': 'NZD_USD',
            'EURJPY=X': 'EUR_JPY',
            'GBPJPY=X': 'GBP_JPY',
            'AUDJPY=X': 'AUD_JPY',
            'EURGBP=X': 'EUR_GBP',
            'EURAUD=X': 'EUR_AUD',
            'GBPAUD=X': 'GBP_AUD',
            'XAUUSD=X': 'XAU_USD',  # Gold
            'XAGUSD=X': 'XAG_USD',  # Silver
        }
        
        # Pip sizes for different instruments
        self.pip_sizes = {
            'EUR_USD': 0.0001, 'GBP_USD': 0.0001, 'AUD_USD': 0.0001, 'NZD_USD': 0.0001,
            'USD_CAD': 0.0001, 'USD_CHF': 0.0001, 'EUR_GBP': 0.0001, 'EUR_AUD': 0.0001,
            'GBP_AUD': 0.0001, 'USD_JPY': 0.01, 'EUR_JPY': 0.01, 'GBP_JPY': 0.01, 
            'AUD_JPY': 0.01, 'XAU_USD': 0.01, 'XAG_USD': 0.001
        }
        
        # Minimum trade sizes (units)
        self.min_trade_size = {
            'EUR_USD': 1, 'GBP_USD': 1, 'USD_JPY': 1, 'USD_CHF': 1,
            'AUD_USD': 1, 'USD_CAD': 1, 'NZD_USD': 1, 'EUR_JPY': 1,
            'GBP_JPY': 1, 'AUD_JPY': 1, 'EUR_GBP': 1, 'EUR_AUD': 1,
            'GBP_AUD': 1, 'XAU_USD': 1, 'XAG_USD': 1
        }
    
    def get_account_details(self) -> Optional[Dict[str, Any]]:
        """Get account details including available balance."""
        try:
            url = f"{self.base_url}/v3/accounts/{self.account_id}"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                account = data.get('account', {})
                
                return {
                    'balance': float(account.get('balance', 0)),
                    'available_balance': float(account.get('marginAvailable', 0)),
                    'currency': account.get('currency', 'USD'),
                    'open_trades': int(account.get('openTradeCount', 0)),
                    'pl': float(account.get('pl', 0))
                }
            else:
                logger.error(f"Failed to get account details: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting account details: {e}")
            return None
    
    def get_current_prices(self, instrument: str) -> Optional[Dict[str, float]]:
        """Get current bid/ask prices for an instrument."""
        try:
            url = f"{self.base_url}/v3/accounts/{self.account_id}/pricing"
            params = {'instruments': instrument}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                prices = data.get('prices', [])
                
                if prices:
                    price_data = prices[0]
                    return {
                        'bid': float(price_data['bids'][0]['price']),
                        'ask': float(price_data['asks'][0]['price']),
                        'timestamp': price_data.get('time', datetime.utcnow().isoformat())
                    }
            else:
                logger.error(f"Failed to get prices for {instrument}: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting prices for {instrument}: {e}")
            return None
    
    def calculate_position_size(self, instrument: str, direction: str, current_price: float, 
                              sl_pips: int = 20) -> float:
        """
        Calculate position size based on 1% risk of ACTUAL account balance.
        Fetches real-time account data from OANDA for accurate calculations.
        
        Args:
            instrument: OANDA instrument (e.g., EUR_USD)
            direction: LONG or SHORT
            current_price: Current market price
            sl_pips: Stop loss distance in pips
            
        Returns:
            Position size in units (positive for LONG, negative for SHORT)
        """
        try:
            # Get real-time account details from OANDA
            account_details = self.get_account_details()
            if not account_details:
                logger.error("Failed to get account details for position sizing")
                return 0
            
            actual_balance = account_details['balance']  # Real account balance
            available_margin = account_details['available_balance']  # Available margin
            
            # Use 0.5% risk of ACTUAL account balance (conservative approach)
            risk_amount = actual_balance * 0.005  # 0.5% risk consistently
            
            logger.info(f"Position sizing for {instrument}: Balance=${actual_balance:.2f}, "
                       f"Available Margin=${available_margin:.2f}, Risk Amount=${risk_amount:.2f} (0.5%)")
            
            # Special handling for Gold (XAU_USD)
            if instrument == 'XAU_USD':
                # Gold moves in $1 increments, so $5 SL = 5 unit price difference
                sl_dollar_value = sl_pips  # For Gold, "pips" are actually dollars
                
                # Calculate maximum units affordable with available margin
                margin_rate = 0.05  # 5% margin requirement for Gold
                required_margin_per_unit = current_price * margin_rate
                max_units_by_margin = available_margin / required_margin_per_unit
                
                # Calculate units by risk (0.5% of actual balance)
                units_by_risk = risk_amount / sl_dollar_value
                
                # Use the smaller of the two limits with safety margin
                max_units = min(max_units_by_margin * 0.8, units_by_risk)  # 80% margin utilization
                
                # OANDA requires whole units for Gold (1, 2, 3, etc.)
                if max_units < 1:
                    logger.warning(f"Insufficient margin for Gold trade. Need 1 unit, can afford {max_units:.3f}")
                    logger.warning(f"Required margin per unit: ${required_margin_per_unit:.2f}, Available: ${available_margin:.2f}")
                    return 0
                
                # Use only whole units for Gold
                units = max(1, int(max_units))
                
                logger.info(f"Gold position calculation: Risk=${risk_amount:.2f} (0.5%), SL=${sl_dollar_value}, "
                           f"MaxByMargin={max_units_by_margin:.3f}, MaxByRisk={units_by_risk:.3f}, "
                           f"Final={units}")
                
                return units if direction == 'LONG' else -units
            
            
            # Standard forex calculation - 1% risk of actual balance
            pip_size = self.pip_sizes.get(instrument, 0.0001)
            
            # Calculate margin requirement per unit
            margin_rate = 0.02  # Assume 2% margin for forex (50:1 leverage)
            if instrument.endswith('_JPY'):
                margin_rate = 0.025  # Slightly higher for JPY pairs
            
            required_margin_per_unit = current_price * margin_rate
            max_units_by_margin = available_margin / required_margin_per_unit
            
            # Calculate pip value per unit in account currency (USD)
            if instrument.endswith('_JPY'):
                # For JPY pairs, pip value = (pip_size / current_price) * units
                pip_value_per_unit = pip_size / current_price
            elif instrument.startswith('USD_'):
                # For USD base pairs (USD_CHF, USD_CAD), pip value in USD
                pip_value_per_unit = pip_size
            else:
                # For USD quote pairs (EUR_USD, GBP_USD), pip value = pip_size * units
                pip_value_per_unit = pip_size
            
            # Total risk per unit = SL pips × pip value per unit
            total_risk_per_unit = sl_pips * pip_value_per_unit
            
            if total_risk_per_unit <= 0:
                logger.warning(f"Invalid risk calculation for {instrument}")
                return 0
            
            # Calculate units by risk (0.5% of actual balance)
            units_by_risk = risk_amount / total_risk_per_unit
            
            # Use the smaller of risk-based or margin-based limits
            max_units = min(max_units_by_margin * 0.8, units_by_risk)  # 80% margin utilization
            
            # Ensure minimum trade size
            min_size = self.min_trade_size.get(instrument, 1)
            units = max(min_size, int(max_units))
            
            # Additional safety check for available margin
            required_margin = units * required_margin_per_unit
            if required_margin > available_margin:
                # Reduce units to fit available margin
                units = int(available_margin * 0.8 / required_margin_per_unit)
                units = max(min_size, units)
            
            if units < min_size:
                logger.warning(f"Insufficient margin for {instrument} trade. Need {min_size} units, can afford {units}")
                logger.warning(f"Required margin per unit: ${required_margin_per_unit:.2f}, Available: ${available_margin:.2f}")
                return 0
            
            logger.info(f"Forex position calculation for {instrument}: Risk=${risk_amount:.2f} (0.5%), "
                       f"PipValue=${pip_value_per_unit:.5f}, Units={units}, "
                       f"MarginRequired=${units * required_margin_per_unit:.2f}")
            
            # Return positive for LONG, negative for SHORT
            return units if direction == 'LONG' else -units
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0
    
    def place_market_order(self, signal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Place a market order with SL and TP based on scalp signal.
        
        Args:
            signal: Trading signal containing symbol, direction, etc.
            
        Returns:
            Order result with trade ID and details
        """
        try:
            yahoo_symbol = signal.get('symbol', '')
            direction = signal.get('direction', '').upper()
            
            # Map Yahoo symbol to OANDA instrument
            oanda_instrument = self.symbol_map.get(yahoo_symbol)
            if not oanda_instrument:
                logger.warning(f"Unsupported symbol for trading: {yahoo_symbol}")
                return None
            
            # Get account details
            account_details = self.get_account_details()
            if not account_details:
                logger.error("Failed to get account details")
                return None
            
            available_balance = account_details['available_balance']
            if available_balance <= 0:
                logger.warning("No available balance for trading")
                return None
            
            # Get current prices
            prices = self.get_current_prices(oanda_instrument)
            if not prices:
                logger.error(f"Failed to get current prices for {oanda_instrument}")
                return None
            
            bid = prices['bid']
            ask = prices['ask']
            pip_size = self.pip_sizes.get(oanda_instrument, 0.0001)
            
            # Calculate entry price, SL, and TP
            if oanda_instrument == 'XAU_USD':
                # For Gold, use intelligent SL/TP from signal if available, otherwise use $15 SL / $30 TP (increased for better breathing room)
                sl_distance = signal.get('sl_pips', 15.0)  # Default $15 SL for Gold (increased from $5)
                tp_distance = signal.get('tp_pips', 30.0)  # Default $30 TP for Gold (increased from $10)
                
                if direction == 'LONG':
                    entry_price = ask
                    sl_price = ask - sl_distance
                    tp_price = ask + tp_distance
                else:  # SHORT
                    entry_price = bid
                    sl_price = bid + sl_distance
                    tp_price = bid - tp_distance
            else:
                # Standard forex calculation (increased SL for better breathing room)
                if direction == 'LONG':
                    entry_price = ask
                    sl_price = ask - (25 * pip_size)  # 25 pips below entry (increased from 2)
                    tp_price = ask + (50 * pip_size)  # 50 pips above entry (increased from 5)
                else:  # SHORT
                    entry_price = bid
                    sl_price = bid + (25 * pip_size)  # 25 pips above entry (increased from 2)
                    tp_price = bid - (50 * pip_size)  # 50 pips below entry (increased from 5)
            
            # Calculate position size (now fetches account details internally)
            sl_pips = 25 if oanda_instrument != 'XAU_USD' else 15  # 25 pips for forex (increased from 2), $15 for Gold (increased from 5)
            units = self.calculate_position_size(
                oanda_instrument, direction, entry_price, sl_pips=sl_pips
            )
            
            if units == 0:
                logger.warning(f"Cannot calculate valid position size for {oanda_instrument}")
                return None
            
            # **SAFETY CHECK**: Verify no recent identical orders in OANDA
            if self._has_recent_identical_order(oanda_instrument, direction, units):
                logger.warning(f"🚫 Skipping {oanda_instrument} - identical order placed recently")
                return {'success': False, 'error': 'recent_identical_order', 'trade_id': None}
            
            # Format units appropriately (handle fractional for Gold)
            if oanda_instrument == 'XAU_USD':
                units_str = f"{units:.3f}"  # 3 decimal places for Gold
                price_precision = 2  # 2 decimal places for Gold prices
            else:
                units_str = str(int(units))  # Integer units for forex
                price_precision = 5  # 5 decimal places for forex prices
            
            # Create market order with SL and TP
            order_data = {
                "order": {
                    "type": "MARKET",
                    "instrument": oanda_instrument,
                    "units": units_str,
                    "timeInForce": "FOK",  # Fill or Kill for market orders
                    "positionFill": "DEFAULT",
                    "stopLossOnFill": {
                        "price": f"{sl_price:.{price_precision}f}",
                        "triggerMode": "TOP_OF_BOOK"
                    },
                    "takeProfitOnFill": {
                        "price": f"{tp_price:.{price_precision}f}"
                    }
                }
            }
            
            # Submit order
            url = f"{self.base_url}/v3/accounts/{self.account_id}/orders"
            response = requests.post(url, headers=self.headers, json=order_data, timeout=15)
            
            if response.status_code == 201:
                result = response.json()
                order_fill = result.get('orderFillTransaction', {})
                order_create = result.get('orderCreateTransaction', {})
                
                # Extract trade ID (try multiple possible fields)
                trade_id = (order_fill.get('tradeID') or 
                           order_fill.get('id') or 
                           order_create.get('id') or
                           f"OANDA_{int(datetime.utcnow().timestamp())}")
                
                trade_result = {
                    'success': True,
                    'order_id': order_create.get('id'),
                    'trade_id': trade_id,
                    'instrument': oanda_instrument,
                    'units': units,
                    'direction': direction,
                    'entry_price': float(order_fill.get('price', entry_price)),
                    'sl_price': sl_price,
                    'tp_price': tp_price,
                    'risk_amount': available_balance * 0.01,
                    'risk_percent': 1.0,
                    'timestamp': datetime.utcnow().isoformat(),
                    'signal_id': signal.get('id', 'unknown')
                }
                
                logger.info(f"✅ Order placed: {oanda_instrument} {direction} {abs(units)} units @ {entry_price}")
                return trade_result
                
            else:
                logger.error(f"Failed to place order: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f"Order failed: {response.status_code}",
                    'details': response.text
                }
                
        except Exception as e:
            logger.error(f"Error placing market order: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_open_trades(self) -> List[Dict[str, Any]]:
        """Get list of open trades."""
        try:
            url = f"{self.base_url}/v3/accounts/{self.account_id}/trades"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('trades', [])
            else:
                logger.error(f"Failed to get open trades: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting open trades: {e}")
            return []
    
    def close_trade(self, trade_id: str) -> bool:
        """Close a specific trade."""
        try:
            url = f"{self.base_url}/v3/accounts/{self.account_id}/trades/{trade_id}/close"
            response = requests.put(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                logger.info(f"✅ Trade {trade_id} closed successfully")
                return True
            else:
                logger.error(f"Failed to close trade {trade_id}: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error closing trade {trade_id}: {e}")
            return False
    
    def get_trade_status(self, trade_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific trade."""
        try:
            # First check if trade is still open
            url = f"{self.base_url}/v3/accounts/{self.account_id}/trades/{trade_id}"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                trade_data = data.get('trade', {})
                return {
                    'trade_id': trade_id,
                    'state': 'OPEN',
                    'currentUnits': trade_data.get('currentUnits'),
                    'price': trade_data.get('price'),
                    'unrealizedPL': trade_data.get('unrealizedPL'),
                    'openTime': trade_data.get('openTime')
                }
            elif response.status_code == 404:
                # Trade not found, check transaction history for closure
                return self._get_closed_trade_details(trade_id)
            else:
                logger.error(f"Error getting trade status {trade_id}: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting trade status for {trade_id}: {e}")
            return None
    
    def _get_closed_trade_details(self, trade_id: str) -> Optional[Dict[str, Any]]:
        """Get details of a closed trade from transaction history."""
        try:
            # Get recent transactions to find trade closure
            url = f"{self.base_url}/v3/accounts/{self.account_id}/transactions"
            params = {
                'type': 'ORDER_FILL,TRADE_CLOSE',
                'count': 100  # Check last 100 transactions
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                transactions = data.get('transactions', [])
                
                # Look for trade close transaction
                for txn in reversed(transactions):  # Start from most recent
                    if (txn.get('type') == 'ORDER_FILL' and 
                        str(txn.get('tradeOpened', {}).get('tradeID')) == str(trade_id)):
                        # This is the opening transaction, keep looking
                        continue
                    elif (txn.get('type') == 'ORDER_FILL' and 
                          str(txn.get('tradeClosed', {}).get('tradeID')) == str(trade_id)):
                        # Found the closing transaction
                        trade_closed = txn.get('tradeClosed', {})
                        return {
                            'trade_id': trade_id,
                            'state': 'CLOSED',
                            'price': txn.get('price'),
                            'realizedPL': trade_closed.get('realizedPL'),
                            'closeTime': txn.get('time'),
                            'units': trade_closed.get('units')
                        }
                
                # If not found in recent transactions, assume closed with unknown details
                return {
                    'trade_id': trade_id,
                    'state': 'CLOSED',
                    'price': None,
                    'realizedPL': None,
                    'closeTime': None,
                    'units': None
                }
            else:
                logger.error(f"Error getting transaction history: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting closed trade details for {trade_id}: {e}")
            return None
    
    def _has_recent_identical_order(self, instrument: str, direction: str, units: float) -> bool:
        """Check if an identical order was placed recently (within 3 minutes) with enhanced checks."""
        try:
            from datetime import datetime
            import hashlib
            
            # Create a unique order signature for tracking
            order_signature = f"{instrument}_{direction}_{abs(units):.0f}"
            order_hash = hashlib.md5(order_signature.encode()).hexdigest()[:8]
            
            # Check in-memory cache first (fastest check)
            if hasattr(self, '_recent_orders_cache'):
                current_time = datetime.now()
                # Clean old entries (older than 5 minutes)
                self._recent_orders_cache = {
                    k: v for k, v in self._recent_orders_cache.items() 
                    if (current_time - v['timestamp']).total_seconds() < 300
                }
                
                # Check if this order signature exists recently
                if order_hash in self._recent_orders_cache:
                    time_since = (current_time - self._recent_orders_cache[order_hash]['timestamp']).total_seconds()
                    if time_since < 180:  # 3 minutes
                        logger.warning(f"🚫 BLOCKED: Identical order in cache - {instrument} {direction} {units} units (blocked for {180-time_since:.0f}s)")
                        return True
            else:
                self._recent_orders_cache = {}
            
            # Get recent transactions from OANDA
            url = f"{self.base_url}/v3/accounts/{self.account_id}/transactions"
            params = {
                'count': 30,  # Check last 30 transactions (increased from 20)
                'type': 'ORDER_FILL'  # Only filled orders
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            if response.status_code != 200:
                logger.warning(f"Could not verify recent orders: {response.status_code}")
                return False  # If we can't check, allow the order
            
            transactions = response.json().get('transactions', [])
            current_time = datetime.now()
            
            for transaction in transactions:
                # Check if transaction is recent (within 3 minutes)
                transaction_time_str = transaction.get('time', '')
                if not transaction_time_str:
                    continue
                    
                # Parse OANDA timestamp format
                try:
                    transaction_time = datetime.fromisoformat(transaction_time_str.replace('Z', '+00:00'))
                    time_diff = current_time - transaction_time.replace(tzinfo=None)
                    
                    if time_diff.total_seconds() > 180:  # Older than 3 minutes (increased from 2)
                        continue
                    
                    # Check if same instrument, direction, and similar size
                    tx_instrument = transaction.get('instrument', '')
                    tx_units = float(transaction.get('units', 0))
                    tx_direction = 'LONG' if tx_units > 0 else 'SHORT'
                    
                    # More strict matching criteria
                    if (tx_instrument == instrument and 
                        tx_direction == direction and 
                        abs(abs(tx_units) - abs(units)) < abs(units) * 0.05):  # Within 5% size difference (tightened from 10%)
                        
                        logger.warning(f"🚫 BLOCKED: Found recent identical order in OANDA - {tx_instrument} {tx_direction} {tx_units} units ({time_diff.total_seconds():.0f}s ago)")
                        
                        # Add to cache to prevent future duplicates
                        self._recent_orders_cache[order_hash] = {
                            'timestamp': current_time,
                            'details': f"{instrument} {direction} {units}"
                        }
                        return True
                        
                except Exception as parse_error:
                    logger.debug(f"Error parsing transaction time: {parse_error}")
                    continue
            
            # No duplicates found, add this order to cache as "about to be placed"
            self._recent_orders_cache[order_hash] = {
                'timestamp': current_time,
                'details': f"{instrument} {direction} {units}"
            }
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking recent orders: {e}")
            return False  # If check fails, allow the order