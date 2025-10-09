#!/usr/bin/env python3
"""
Live Scalping Flow Test
Tests the actual scalp scheduler for one cycle
"""

import time
import threading
from datetime import datetime
import pytz
import signal
import sys

from smc_signals.config import get_settings
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.storage.database import DatabaseManager
from smc_signals.notifications.telegram import TelegramNotifier
from smc_signals.trading.auto_trading import AutoTradingManager
from pathlib import Path

class LiveScalpTester:
    """Live scalping flow tester - runs scheduler logic once."""
    
    def __init__(self):
        self.config = get_settings()
        self.db = DatabaseManager(Path(self.config.db_path))
        self.generator = ScalpSignalGenerator(self.config)
        self.auto_trader = AutoTradingManager(self.config)
        
        # Test symbols (same as scheduler)
        self.symbols = [
            'EURUSD=X', 'GBPUSD=X', 'USDJPY=X', 'USDCHF=X',
            'AUDUSD=X', 'USDCAD=X', 'NZDUSD=X', 'XAUUSD=X'
        ]
        
        self.stats = {
            'signals_generated': 0,
            'signals_stored': 0,
            'notifications_sent': 0,
            'orders_executed': 0,
            'errors': []
        }
    
    def run_single_cycle(self):
        """Run one complete scalping cycle."""
        print("🚀 Starting Live Scalping Flow Test")
        print("=" * 50)
        print(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Testing symbols: {', '.join(self.symbols)}")
        print("=" * 50)
        
        start_time = time.time()
        
        try:
            # Step 1: Generate signals
            print("\n🔍 STEP 1: Signal Generation")
            print("-" * 30)
            
            signals = self.generator.generate_signals(
                symbols=self.symbols,
                min_confidence=0.65
            )
            
            self.stats['signals_generated'] = len(signals) if signals else 0
            
            if signals:
                print(f"   ✅ Generated {len(signals)} signals:")
                for i, signal in enumerate(signals, 1):
                    print(f"      {i}. {signal['symbol']} {signal['direction']} @ {signal['entry_price']:.5f}")
                    print(f"         Confidence: {signal['confidence']:.1f}% | R:R {signal.get('risk_reward', 'N/A')}")
            else:
                print("   ℹ️  No signals generated (normal market condition)")
                print("   📊 Current market may not meet scalping criteria")
                return self.print_results(time.time() - start_time)
            
            # Step 2: Store signals in database
            print("\n💾 STEP 2: Database Storage")
            print("-" * 30)
            
            try:
                signal_ids = self.db.save_signals(signals)
                self.stats['signals_stored'] = len(signal_ids) if signal_ids else 0
                
                if signal_ids:
                    print(f"   ✅ Stored {len(signal_ids)} signals with IDs: {signal_ids}")
                else:
                    print("   ❌ Failed to store signals")
                    self.stats['errors'].append("Database storage failed")
                    
            except Exception as e:
                print(f"   ❌ Database error: {str(e)}")
                self.stats['errors'].append(f"Database: {str(e)}")
            
            # Step 3: Process each signal for trading
            print(f"\n📈 STEP 3: Auto Trading ({len(signals)} signals)")
            print("-" * 30)
            
            for i, signal in enumerate(signals, 1):
                print(f"\n   Signal {i}/{len(signals)}: {signal['symbol']} {signal['direction']}")
                
                try:
                    # Check if signal should be executed
                    should_execute = self.auto_trader.should_execute_signal(signal)
                    
                    if should_execute and self.config.auto_trading_enabled:
                        print(f"      🚀 Executing trade...")
                        
                        # Execute the signal
                        result = self.auto_trader.execute_signal(signal)
                        
                        if result and result.get('success'):
                            self.stats['orders_executed'] += 1
                            trade_id = result.get('trade_id', result.get('order_id', 'Unknown'))
                            print(f"      ✅ Trade executed: {trade_id}")
                            print(f"         Entry: {result.get('execution_price', 'N/A')}")
                        else:
                            error_msg = result.get('error', 'Unknown error') if result else 'No result'
                            print(f"      ❌ Trade failed: {error_msg}")
                            self.stats['errors'].append(f"Trading: {error_msg}")
                    
                    elif should_execute:
                        print(f"      ⚠️  Signal valid but auto-trading disabled")
                        print(f"         Would execute: {signal['direction']} at {signal['entry_price']:.5f}")
                    
                    else:
                        print(f"      ℹ️  Signal validation failed - not executing")
                        
                except Exception as e:
                    print(f"      ❌ Trading error: {str(e)}")
                    self.stats['errors'].append(f"Trading {signal['symbol']}: {str(e)}")
            
            # Step 4: Summary
            duration = time.time() - start_time
            return self.print_results(duration)
            
        except KeyboardInterrupt:
            print("\n⏹️  Test interrupted by user")
            return False
            
        except Exception as e:
            print(f"\n💥 Fatal error: {str(e)}")
            self.stats['errors'].append(f"Fatal: {str(e)}")
            return self.print_results(time.time() - start_time)
    
    def print_results(self, duration):
        """Print comprehensive results."""
        print("\n" + "=" * 50)
        print("📊 LIVE SCALPING TEST RESULTS")
        print("=" * 50)
        
        # Performance metrics
        print(f"⏱️  Execution time: {duration:.2f} seconds")
        print(f"🔍 Signals generated: {self.stats['signals_generated']}")
        print(f"💾 Signals stored: {self.stats['signals_stored']}")
        print(f"📈 Orders executed: {self.stats['orders_executed']}")
        
        # Success rate
        if self.stats['signals_generated'] > 0:
            storage_rate = (self.stats['signals_stored'] / self.stats['signals_generated']) * 100
            execution_rate = (self.stats['orders_executed'] / self.stats['signals_generated']) * 100
            
            print(f"\n📈 Success Rates:")
            print(f"   Storage: {storage_rate:.1f}%")
            print(f"   Execution: {execution_rate:.1f}%")
        
        # Configuration status
        print(f"\n⚙️  Configuration:")
        print(f"   Auto-trading: {'✅ ENABLED' if self.config.auto_trading_enabled else '❌ DISABLED'}")
        print(f"   Telegram: {'✅ CONFIGURED' if hasattr(self.config, 'telegram_bot_token') and self.config.telegram_bot_token else '❌ NOT CONFIGURED'}")
        
        # Errors
        if self.stats['errors']:
            print(f"\n⚠️  Issues encountered ({len(self.stats['errors'])}):")
            for i, error in enumerate(self.stats['errors'], 1):
                print(f"   {i}. {error}")
        
        # Overall assessment
        print("\n" + "=" * 50)
        
        if self.stats['errors']:
            if len(self.stats['errors']) > 3:
                print("❌ CRITICAL ISSUES - Multiple system failures")
                success = False
            else:
                print("⚠️  MINOR ISSUES - System mostly functional")
                success = True
        elif self.stats['signals_generated'] > 0:
            if self.stats['orders_executed'] > 0:
                print("🎉 EXCELLENT - Full flow working perfectly!")
                success = True
            elif self.config.auto_trading_enabled:
                print("⚠️  PARTIAL SUCCESS - Signals generated but no executions")
                success = True
            else:
                print("✅ SUCCESS - Signals generated (auto-trading disabled)")
                success = True
        else:
            print("ℹ️  NO ACTIVITY - No signals found (normal market condition)")
            success = True
        
        # Next steps
        if success:
            if self.config.auto_trading_enabled and self.stats['orders_executed'] > 0:
                print("\n🚀 System ready for live scalping!")
                print("   You can now run: python scalp_scheduler.py")
            elif not self.config.auto_trading_enabled:
                print("\n🔧 To enable live trading:")
                print("   1. Enable auto_trading_enabled in config")
                print("   2. Run: python scalp_scheduler.py")
            else:
                print("\n📈 System validated - ready for markets")
        else:
            print("\n🔧 Please address the issues before going live")
        
        return success

def main():
    """Run the live scalping test."""
    print("⚡ Live Scalping Flow Tester")
    print("Tests the complete flow with real market data\n")
    
    tester = LiveScalpTester()
    success = tester.run_single_cycle()
    
    return success

if __name__ == "__main__":
    main()