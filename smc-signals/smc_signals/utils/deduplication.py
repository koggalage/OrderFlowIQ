#!/usr/bin/env python3
"""
Signal Deduplication Manager
Prevents duplicate signals from being processed multiple times
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Set
import json
import hashlib
from pathlib import Path

class SignalDeduplicationManager:
    """Manages signal deduplication to prevent duplicate processing"""
    
    def __init__(self, cache_file: str = "signal_cache.json"):
        self.cache_file = Path(cache_file)
        self.signal_cache: Dict[str, Dict] = {}
        self.processed_signals: Set[str] = set()
        self.load_cache()
    
    def load_cache(self):
        """Load existing signal cache from file"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r') as f:
                    data = json.load(f)
                    self.signal_cache = data.get('signals', {})
                    self.processed_signals = set(data.get('processed', []))
            except Exception:
                self.signal_cache = {}
                self.processed_signals = set()
    
    def save_cache(self):
        """Save signal cache to file"""
        try:
            data = {
                'signals': self.signal_cache,
                'processed': list(self.processed_signals)
            }
            with open(self.cache_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass  # Fail silently to not break main flow
    
    def try_register_signal_atomic(self, signal: Dict[str, Any], time_window_minutes: int = 15) -> bool:
        """
        Atomically check for duplicates and register signal if unique.
        This prevents race conditions where duplicates slip through during checking.
        
        Returns:
            True: Signal is unique and has been registered
            False: Signal is a duplicate and was rejected
        """
        current_time = datetime.now()
        signal_key = self.generate_signal_key(signal)
        
        # **CRITICAL CHECK 1**: Exact match in processed signals
        if signal_key in self.processed_signals:
            return False
        
        # **CRITICAL CHECK 2**: Similar signals within time window
        symbol = signal.get('symbol', '').replace('=X', '')
        direction = signal.get('direction', '').upper()
        entry_price = signal.get('entry_price', 0)
        
        # Define pip size for different pairs
        pip_sizes = {
            'USDJPY': 0.01, 'EURJPY': 0.01, 'GBPJPY': 0.01,
            'AUDJPY': 0.01, 'NZDJPY': 0.01, 'CADJPY': 0.01, 'CHFJPY': 0.01
        }
        pip_size = pip_sizes.get(symbol, 0.0001)
        pip_tolerance = 3 * pip_size  # Tighter tolerance: 3 pips instead of 5
        
        # Check all cached signals for similarity
        for cached_key, cached_data in list(self.signal_cache.items()):
            cached_time = datetime.fromisoformat(cached_data['timestamp'])
            time_diff = current_time - cached_time
            
            # Remove old entries (older than 1 hour)
            if time_diff > timedelta(hours=1):
                del self.signal_cache[cached_key]
                if cached_key in self.processed_signals:
                    self.processed_signals.remove(cached_key)
                continue
            
            # Check if within time window
            if time_diff <= timedelta(minutes=time_window_minutes):
                cached_symbol = cached_data.get('symbol', '').replace('=X', '')
                cached_direction = cached_data.get('direction', '').upper()
                cached_price = cached_data.get('entry_price', 0)
                
                # Same pair and direction
                if cached_symbol == symbol and cached_direction == direction:
                    # Check price tolerance
                    price_diff = abs(float(entry_price) - float(cached_price))
                    if price_diff <= pip_tolerance:
                        return False  # Duplicate found
        
        # **ATOMIC REGISTRATION**: Signal is unique, register it immediately
        self.signal_cache[signal_key] = {
            'symbol': signal.get('symbol'),
            'direction': signal.get('direction'),
            'entry_price': signal.get('entry_price'),
            'pattern': signal.get('pattern'),
            'timestamp': current_time.isoformat(),
            'confidence': signal.get('confidence')
        }
        
        # Add to processed set
        self.processed_signals.add(signal_key)
        
        # Save cache immediately
        self.save_cache()
        
        return True  # Signal registered successfully
    
    def generate_signal_key(self, signal: Dict[str, Any]) -> str:
        """Generate unique key for signal based on core characteristics"""
        symbol = signal.get('symbol', '').replace('=X', '')
        direction = signal.get('direction', '').upper()
        pattern = signal.get('pattern', 'unknown')
        entry_price = signal.get('entry_price', 0)
        
        # Round entry price to 4 decimal places to handle minor variations
        price_rounded = round(float(entry_price), 4)
        
        # Create deterministic key
        key_data = f"{symbol}_{direction}_{pattern}_{price_rounded}"
        return hashlib.md5(key_data.encode()).hexdigest()[:12]
    
    def is_duplicate_signal(self, signal: Dict[str, Any], time_window_minutes: int = 15) -> bool:
        """
        Check if signal is a duplicate within time window
        
        Criteria for duplicate:
        1. Same currency pair (symbol)
        2. Same direction (LONG/SHORT)  
        3. Same or similar pattern
        4. Within specified time window (default 15 minutes)
        5. Entry price within 5 pips tolerance
        """
        current_time = datetime.now()
        signal_key = self.generate_signal_key(signal)
        
        # Check exact match first
        if signal_key in self.processed_signals:
            return True
        
        # Check for similar signals within time window
        symbol = signal.get('symbol', '').replace('=X', '')
        direction = signal.get('direction', '').upper()
        entry_price = signal.get('entry_price', 0)
        
        # Define pip size for different pairs
        pip_sizes = {
            'USDJPY': 0.01,
            'EURJPY': 0.01, 
            'GBPJPY': 0.01,
            'AUDJPY': 0.01,
            'NZDJPY': 0.01,
            'CADJPY': 0.01,
            'CHFJPY': 0.01
        }
        pip_size = pip_sizes.get(symbol, 0.0001)  # Default 0.0001 for most pairs
        pip_tolerance = 5 * pip_size  # 5 pips tolerance
        
        # Check cached signals for similar ones
        for cached_key, cached_data in list(self.signal_cache.items()):
            cached_time = datetime.fromisoformat(cached_data['timestamp'])
            time_diff = current_time - cached_time
            
            # Remove old entries (older than 1 hour)
            if time_diff > timedelta(hours=1):
                del self.signal_cache[cached_key]
                continue
            
            # Check if within time window
            if time_diff <= timedelta(minutes=time_window_minutes):
                cached_symbol = cached_data.get('symbol', '').replace('=X', '')
                cached_direction = cached_data.get('direction', '').upper()
                cached_price = cached_data.get('entry_price', 0)
                
                # Same pair and direction
                if cached_symbol == symbol and cached_direction == direction:
                    # Check price tolerance
                    price_diff = abs(float(entry_price) - float(cached_price))
                    if price_diff <= pip_tolerance:
                        return True
        
        return False
    
    def register_signal(self, signal: Dict[str, Any]) -> str:
        """Register a new signal to prevent future duplicates"""
        signal_key = self.generate_signal_key(signal)
        current_time = datetime.now()
        
        # Add to cache
        self.signal_cache[signal_key] = {
            'symbol': signal.get('symbol'),
            'direction': signal.get('direction'),
            'entry_price': signal.get('entry_price'),
            'pattern': signal.get('pattern'),
            'timestamp': current_time.isoformat(),
            'confidence': signal.get('confidence')
        }
        
        # Add to processed set
        self.processed_signals.add(signal_key)
        
        # Save cache
        self.save_cache()
        
        return signal_key
    
    def cleanup_old_entries(self, hours: int = 4):
        """Clean up old cache entries"""
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=hours)
        
        # Clean signal cache
        to_remove = []
        for key, data in self.signal_cache.items():
            if datetime.fromisoformat(data['timestamp']) < cutoff_time:
                to_remove.append(key)
        
        for key in to_remove:
            del self.signal_cache[key]
            self.processed_signals.discard(key)
        
        self.save_cache()
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get statistics about cached signals"""
        current_time = datetime.now()
        recent_count = 0
        
        for data in self.signal_cache.values():
            signal_time = datetime.fromisoformat(data['timestamp'])
            if current_time - signal_time <= timedelta(hours=1):
                recent_count += 1
        
        return {
            'total_cached': len(self.signal_cache),
            'recent_1hour': recent_count,
            'processed_signals': len(self.processed_signals)
        }


# Global instance
_deduplication_manager = None

def get_deduplication_manager() -> SignalDeduplicationManager:
    """Get global deduplication manager instance"""
    global _deduplication_manager
    if _deduplication_manager is None:
        _deduplication_manager = SignalDeduplicationManager()
    return _deduplication_manager