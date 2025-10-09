#!/usr/bin/env python3
"""
Comprehensive Scalping Flow Test
Tests all components: Signal Detection -> Telegram -> Order Placement -> Journal Entry
"""

import time
import threading
from datetime import datetime, timedelta
import pytz
import json
from pathlib import Path

from smc_signals.config import get_settings
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.storage.database import DatabaseManager
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.trading.auto_trading import AutoTradingManager
from smc_signals.utils.logging import setup_logger

# Import journal manager
try:
    from smc_signals.journal.manager import JournalManager
    journal_available = True
except ImportError:
    journal_available = False

logger = setup_logger(__name__)

class FullScalpFlowTester:
    """Comprehensive tester for the entire scalping workflow."""
    
    def __init__(self):
        self.config = get_settings()
        self.db = DatabaseManager(Path(self.config.db_path))
        self.generator = ScalpSignalGenerator(self.config)
        self.notifier = TelegramNotifier(self.config, signal_type="SCALP")
        self.auto_trader = AutoTradingManager(self.config)
        
        if journal_available:
            self.journal = JournalManager()
        else:
            self.journal = None
        
        # Test symbols - focus on active pairs
        self.test_symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'XAUUSD=X']
        
        self.test_results = {
            'signal_detection': False,
            'telegram_send': False,
            'order_placement': False,
            'journal_entry': False,
            'errors': []
        }
    
    def test_signal_detection(self):
        """Test 1: Signal Detection"""
        print("\n🔍 Testing Signal Detection...")
        try:
            # Generate signals for test symbols
            all_signals = []
            
            # Generate signals for all test symbols at once
            print(f"   Testing symbols: {', '.join(self.test_symbols)}")
            signals = self.generator.generate_signals(
                symbols=self.test_symbols,
                min_confidence=0.60  # Lower threshold for testing
            )
            
            if signals:
                all_signals.extend(signals)
                print(f"   ✅ Generated {len(signals)} signals across all symbols")
                for signal in signals:
                    print(f"      - {signal['symbol']}: {signal['direction']} ({signal['confidence']:.2f})")
            else:
                print(f"   ℹ️  No signals generated (normal market condition)")
            
            if all_signals:
                self.test_results['signal_detection'] = True
                print(f"\n✅ Signal Detection: SUCCESS - {len(all_signals)} total signals")
                
                # Store the first signal for further testing
                self.test_signal = all_signals[0]
                return all_signals
            else:
                print("\n⚠️  Signal Detection: No signals generated (normal market condition)")
                # Create a mock signal for testing other components
                self.test_signal = self._create_mock_signal()
                return [self.test_signal]
                
        except Exception as e:
            error = f"Signal Detection Error: {str(e)}"
            self.test_results['errors'].append(error)
            print(f"\n❌ {error}")
            return []
    
    def _create_mock_signal(self):
        """Create a mock signal for testing purposes."""
        return {
            'id': 'test_signal_' + str(int(time.time())),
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
            'conditions': ['mock_condition'],
            'created_at': datetime.now(pytz.UTC)
        }
    
    def test_telegram_notification(self, signal):
        """Test 2: Telegram Notification"""
        print("\n📱 Testing Telegram Notification...")
        try:
            # Test telegram configuration
            if not hasattr(self.config, 'telegram_bot_token') or not self.config.telegram_bot_token:
                print("   ⚠️  Telegram not configured - skipping notification test")
                return True
            
            # Send test notification
            result = self.notifier.send_signal_notification(signal)
            
            if result:
                self.test_results['telegram_send'] = True
                print("   ✅ Telegram notification sent successfully")
                return True
            else:
                print("   ❌ Telegram notification failed")
                return False
                
        except Exception as e:
            error = f"Telegram Notification Error: {str(e)}"
            self.test_results['errors'].append(error)
            print(f"   ❌ {error}")
            return False
    
    def test_order_placement(self, signal):
        """Test 3: Order Placement (Demo Mode)"""
        print("\n📈 Testing Order Placement...")
        try:
            # Check if auto-trading is enabled
            if not self.config.auto_trading_enabled:
                print("   ℹ️  Auto-trading disabled - testing order validation only")
                
                # Test order validation
                is_valid = self.auto_trader.validate_signal(signal)
                if is_valid:
                    print("   ✅ Signal validation: PASSED")
                    self.test_results['order_placement'] = True
                    return True
                else:
                    print("   ❌ Signal validation: FAILED")
                    return False
            
            # If auto-trading is enabled, place order in demo mode
            result = self.auto_trader.execute_signal(signal, demo_mode=True)
            
            if result and result.get('success'):
                self.test_results['order_placement'] = True
                print(f"   ✅ Demo order placed: {result.get('order_id', 'N/A')}")
                return result
            else:
                error_msg = result.get('error', 'Unknown error') if result else 'No result'
                print(f"   ❌ Order placement failed: {error_msg}")
                return False
                
        except Exception as e:
            error = f"Order Placement Error: {str(e)}"
            self.test_results['errors'].append(error)
            print(f"   ❌ {error}")
            return False
    
    def test_journal_entry(self, signal, order_result=None):
        """Test 4: Journal Entry"""
        print("\n📝 Testing Journal Entry...")
        try:
            if not self.journal:
                print("   ⚠️  Journal module not available - skipping journal test")
                return True
            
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
            
            # Record in journal
            entry_id = self.journal.record_trade_entry(journal_data)
            
            if entry_id:
                self.test_results['journal_entry'] = True
                print(f"   ✅ Journal entry created: {entry_id}")
                return entry_id
            else:
                print("   ❌ Journal entry failed")
                return False
                
        except Exception as e:
            error = f"Journal Entry Error: {str(e)}"
            self.test_results['errors'].append(error)
            print(f"   ❌ {error}")
            return False
    
    def test_database_storage(self, signal):
        """Test 5: Database Storage"""
        print("\n💾 Testing Database Storage...")
        try:
            # Store signal in database
            signal_id = self.db.store_signal(signal)
            
            if signal_id:
                print(f"   ✅ Signal stored in database: {signal_id}")
                
                # Verify retrieval
                retrieved = self.db.get_signal(signal_id)
                if retrieved:
                    print("   ✅ Signal retrieval verified")
                    return True
                else:
                    print("   ❌ Signal retrieval failed")
                    return False
            else:
                print("   ❌ Signal storage failed")
                return False
                
        except Exception as e:
            error = f"Database Storage Error: {str(e)}"
            self.test_results['errors'].append(error)
            print(f"   ❌ {error}")
            return False
    
    def run_full_test(self):
        """Run complete scalping flow test."""
        print("🚀 Starting Full Scalping Flow Test")
        print("=" * 50)
        
        start_time = time.time()
        
        # Test 1: Signal Detection
        signals = self.test_signal_detection()
        if not signals:
            print("\n❌ Cannot continue without signals")
            return self.print_results()
        
        test_signal = signals[0]
        
        # Test 2: Database Storage
        self.test_database_storage(test_signal)
        
        # Test 3: Telegram Notification
        self.test_telegram_notification(test_signal)
        
        # Test 4: Order Placement
        order_result = self.test_order_placement(test_signal)
        
        # Test 5: Journal Entry
        self.test_journal_entry(test_signal, order_result)
        
        # Print results
        duration = time.time() - start_time
        print(f"\n⏱️  Test completed in {duration:.2f} seconds")
        
        return self.print_results()
    
    def print_results(self):
        """Print comprehensive test results."""
        print("\n" + "=" * 50)
        print("📊 SCALPING FLOW TEST RESULTS")
        print("=" * 50)
        
        total_tests = len(self.test_results) - 1  # Exclude 'errors'
        passed_tests = sum(1 for k, v in self.test_results.items() if k != 'errors' and v)
        
        print(f"Overall Status: {passed_tests}/{total_tests} tests passed")
        print()
        
        # Individual test results
        test_names = {
            'signal_detection': '🔍 Signal Detection',
            'telegram_send': '📱 Telegram Notification',
            'order_placement': '📈 Order Placement',
            'journal_entry': '📝 Journal Entry'
        }
        
        for key, name in test_names.items():
            status = "✅ PASS" if self.test_results[key] else "❌ FAIL"
            print(f"{name}: {status}")
        
        # Print errors if any
        if self.test_results['errors']:
            print("\n⚠️  Errors encountered:")
            for error in self.test_results['errors']:
                print(f"   - {error}")
        
        # Overall assessment
        print("\n" + "=" * 50)
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED - Scalping flow is fully operational!")
        elif passed_tests >= 2:
            print("⚠️  PARTIAL SUCCESS - Some components need attention")
        else:
            print("❌ CRITICAL ISSUES - Major components failing")
        
        return passed_tests == total_tests

def main():
    """Run the full scalping flow test."""
    try:
        tester = FullScalpFlowTester()
        success = tester.run_full_test()
        
        if success:
            print("\n🚀 Ready for live scalping!")
        else:
            print("\n🔧 Please address the issues before going live")
            
        return success
        
    except KeyboardInterrupt:
        print("\n⏹️  Test interrupted by user")
        return False
    except Exception as e:
        print(f"\n💥 Fatal error: {str(e)}")
        return False

if __name__ == "__main__":
    main()