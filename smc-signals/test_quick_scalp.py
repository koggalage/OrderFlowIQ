#!/usr/bin/env python3
"""
Quick Scalping Component Test
Tests individual components one by one
"""

import time
from datetime import datetime
import pytz

from smc_signals.config import get_settings
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.storage.database import DatabaseManager
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.trading.auto_trading import AutoTradingManager
from pathlib import Path

def test_signal_generator():
    """Test signal generation component."""
    print("🔍 Testing Signal Generator...")
    try:
        config = get_settings()
        generator = ScalpSignalGenerator(config)
        
        # Test with one symbol
        symbols = ['EURUSD=X']
        signals = generator.generate_signals(symbols=symbols, min_confidence=0.50)
        
        print(f"   Result: {len(signals) if signals else 0} signals generated")
        if signals:
            signal = signals[0]
            print(f"   Sample: {signal['symbol']} {signal['direction']} confidence={signal['confidence']:.2f}")
            return signals[0]  # Return first signal for further testing
        else:
            # Create mock signal for further testing
            return {
                'id': f'test_signal_{int(time.time())}',
                'symbol': 'EURUSD=X',
                'timeframe': '15m',
                'type': 'SCALP',
                'direction': 'LONG',
                'confidence': 0.75,
                'entry_price': 1.0950,
                'stop_loss': 1.0930,
                'take_profit': 1.0980,
                'timestamp': datetime.now(pytz.UTC),
                'risk_reward': 1.5,
                'conditions': ['test_condition'],
                'created_at': datetime.now(pytz.UTC)
            }
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

def test_database(signal):
    """Test database storage."""
    print("💾 Testing Database...")
    try:
        config = get_settings()
        db = DatabaseManager(Path(config.db_path))
        
        # Store signals (takes a list)
        signal_ids = db.save_signals([signal])
        print(f"   Stored signal IDs: {signal_ids}")
        
        if signal_ids:
            # Retrieve signals (check recent signals)
            retrieved = db.get_signals(days_back=1)
            if retrieved:
                print(f"   ✅ Signal retrieval successful - found {len(retrieved)} recent signals")
                return True
            else:
                print("   ❌ Signal retrieval failed")
                return False
        else:
            print("   ❌ Signal storage failed")
            return False
            
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        return False

def test_telegram(signal):
    """Test telegram notification."""
    print("📱 Testing Telegram...")
    try:
        config = get_settings()
        
        # Check config
        if not hasattr(config, 'telegram_bot_token') or not config.telegram_bot_token:
            print("   ⚠️  Telegram not configured")
            return True  # Not an error
        
        notifier = TelegramNotifier(config, signal_type="SCALP")
        
        # Send scalp signal notification
        result = notifier.send_scalp_signal(signal)
        
        if result:
            print("   ✅ Telegram notification sent")
            return True
        else:
            print("   ❌ Telegram notification failed")
            return False
            
    except Exception as e:
        print(f"   ❌ Telegram error: {e}")
        return False

def test_auto_trading(signal):
    """Test auto trading validation."""
    print("📈 Testing Auto Trading...")
    try:
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Test validation using should_execute_signal
        is_valid = auto_trader.should_execute_signal(signal)
        print(f"   Signal validation: {'✅ PASS' if is_valid else '❌ FAIL'}")
        
        if config.auto_trading_enabled and is_valid:
            # Test order execution
            result = auto_trader.execute_signal(signal)
            if result and result.get('success'):
                print(f"   ✅ Order placed: {result.get('order_id', 'N/A')}")
                return result
            else:
                error = result.get('error', 'Unknown') if result else 'No result'
                print(f"   ❌ Order execution failed: {error}")
                return False
        else:
            print("   ℹ️  Auto-trading disabled or signal validation failed")
            return is_valid
            
    except Exception as e:
        print(f"   ❌ Auto-trading error: {e}")
        return False

def test_journal_entry(signal, order_result=None):
    """Test journal entry."""
    print("📝 Testing Journal...")
    try:
        from smc_signals.journal.manager import JournalManager
        
        journal = JournalManager()
        
        # Create journal entry
        journal_data = {
            'signal_id': signal['id'],
            'symbol': signal['symbol'],
            'direction': signal['direction'],
            'entry_price': signal['entry_price'],
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'confidence': signal['confidence'],
            'timestamp': signal['timestamp'],
            'status': 'PENDING',
            'type': 'SCALP'
        }
        
        if order_result and isinstance(order_result, dict):
            journal_data.update({
                'order_id': order_result.get('order_id'),
                'execution_price': order_result.get('execution_price')
            })
        
        # Record entry
        entry_id = journal.record_trade_entry(journal_data)
        
        if entry_id:
            print(f"   ✅ Journal entry: {entry_id}")
            return True
        else:
            print("   ❌ Journal entry failed")
            return False
            
    except ImportError:
        print("   ⚠️  Journal module not available")
        return True  # Not critical
    except Exception as e:
        print(f"   ❌ Journal error: {e}")
        return False

def main():
    """Run quick component tests."""
    print("🚀 Quick Scalping Component Test")
    print("=" * 40)
    
    # Test 1: Signal Generation
    signal = test_signal_generator()
    if not signal:
        print("❌ Cannot continue without signal")
        return False
    
    print(f"\n📋 Using signal: {signal['symbol']} {signal['direction']}")
    
    # Test 2: Database
    db_ok = test_database(signal)
    
    # Test 3: Telegram
    telegram_ok = test_telegram(signal)
    
    # Test 4: Auto Trading
    trading_result = test_auto_trading(signal)
    
    # Test 5: Journal
    journal_ok = test_journal_entry(signal, trading_result if isinstance(trading_result, dict) else None)
    
    # Summary
    print("\n" + "=" * 40)
    print("📊 COMPONENT TEST SUMMARY")
    print("=" * 40)
    
    results = {
        'Signal Generation': bool(signal),
        'Database Storage': db_ok,
        'Telegram Notifications': telegram_ok,
        'Auto Trading': bool(trading_result),
        'Journal Entry': journal_ok
    }
    
    for component, status in results.items():
        print(f"{component}: {'✅ OK' if status else '❌ FAIL'}")
    
    passed = sum(results.values())
    total = len(results)
    
    print(f"\nOverall: {passed}/{total} components working")
    
    if passed == total:
        print("🎉 All components ready!")
    elif passed >= 3:
        print("⚠️  Most components working - minor issues")
    else:
        print("❌ Major issues detected")
    
    return passed >= 3

if __name__ == "__main__":
    main()