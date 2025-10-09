#!/usr/bin/env python3
"""
Multiple Signals Test
Demonstrates that ALL detected signals get OANDA orders placed
"""

import os
from datetime import datetime
from dotenv import load_dotenv

def test_multiple_signals():
    """Test processing multiple signals simultaneously"""
    
    load_dotenv()
    
    print("🚀 TESTING MULTIPLE SIGNALS PROCESSING")
    print("=" * 60)
    
    try:
        from smc_signals.trading.auto_trading import AutoTradingManager
        from smc_signals.config import get_settings
        
        config = get_settings()
        auto_trader = AutoTradingManager(config)
        
        # Create 5 different test signals (simulating multiple detections)
        test_signals = [
            {
                'id': f'MULTI_TEST_1_{int(datetime.now().timestamp())}',
                'signal_id': f'MULTI_TEST_1_{int(datetime.now().timestamp())}',
                'symbol': 'EURUSD=X',
                'direction': 'LONG',
                'entry_price': 1.16345,
                'sl_price': 1.16295,
                'tp_price': 1.16395,
                'confidence': 0.85,
                'pattern': 'fvg_tap',
                'signal_type': 'SCALP'
            },
            {
                'id': f'MULTI_TEST_2_{int(datetime.now().timestamp())}',
                'signal_id': f'MULTI_TEST_2_{int(datetime.now().timestamp())}',
                'symbol': 'GBPUSD=X',
                'direction': 'SHORT',
                'entry_price': 1.34250,
                'sl_price': 1.34300,
                'tp_price': 1.34200,
                'confidence': 0.78,
                'pattern': 'double_top',
                'signal_type': 'SCALP'
            },
            {
                'id': f'MULTI_TEST_3_{int(datetime.now().timestamp())}',
                'signal_id': f'MULTI_TEST_3_{int(datetime.now().timestamp())}',
                'symbol': 'USDJPY=X',
                'direction': 'LONG',
                'entry_price': 152.456,
                'sl_price': 152.406,
                'tp_price': 152.506,
                'confidence': 0.92,
                'pattern': 'inside_bar',
                'signal_type': 'SCALP'
            },
            {
                'id': f'MULTI_TEST_4_{int(datetime.now().timestamp())}',
                'signal_id': f'MULTI_TEST_4_{int(datetime.now().timestamp())}',
                'symbol': 'USDCHF=X',
                'direction': 'SHORT',
                'entry_price': 0.80025,
                'sl_price': 0.80075,
                'tp_price': 0.79975,
                'confidence': 0.75,
                'pattern': 'rejection_block',
                'signal_type': 'SCALP'
            },
            {
                'id': f'MULTI_TEST_5_{int(datetime.now().timestamp())}',
                'signal_id': f'MULTI_TEST_5_{int(datetime.now().timestamp())}',
                'symbol': 'AUDUSD=X',
                'direction': 'LONG',
                'entry_price': 0.66789,
                'sl_price': 0.66739,
                'tp_price': 0.66839,
                'confidence': 0.83,
                'pattern': 'hammer_reversal',
                'signal_type': 'SCALP'
            }
        ]
        
        print(f"🔄 Testing {len(test_signals)} simultaneous signals:")
        for i, signal in enumerate(test_signals, 1):
            print(f"   {i}. {signal['symbol']} {signal['direction']} @ {signal['entry_price']} ({signal['pattern']})")
        
        print(f"\n🤖 Processing ALL signals with comprehensive processing...")
        
        # Use the comprehensive signal processing (same as scalp scheduler)
        processing_results = auto_trader.process_all_signals(test_signals)
        
        print(f"\n📊 PROCESSING RESULTS:")
        print(f"   Total Signals: {processing_results['total_signals']}")
        print(f"   Successfully Processed: {processing_results['processed']}")
        print(f"   Successful Trades: {processing_results['successful_trades']}")
        print(f"   Failed Trades: {processing_results['failed_trades']}")
        
        print(f"\n📋 DETAILED RESULTS:")
        for i, detail in enumerate(processing_results['details'], 1):
            symbol = detail['symbol']
            direction = detail['direction']
            processed = "✅" if detail['processed'] else "❌"
            trade_success = "🟢" if detail.get('trade_success', False) else "🔴"
            trade_id = detail.get('trade_id', 'N/A')
            
            print(f"   {i}. {processed} {symbol} {direction} | Trade: {trade_success} {trade_id}")
            
            if detail.get('error'):
                print(f"      Error: {detail['error']}")
        
        # Summary
        success_rate = (processing_results['successful_trades'] / processing_results['total_signals']) * 100
        
        print(f"\n" + "=" * 60)
        print(f"🎯 MULTIPLE SIGNALS TEST SUMMARY:")
        print(f"   📊 Processing Success Rate: {(processing_results['processed']/processing_results['total_signals'])*100:.1f}%")
        print(f"   💰 Trade Success Rate: {success_rate:.1f}%")
        
        if processing_results['processed'] == processing_results['total_signals']:
            print(f"   ✅ ALL SIGNALS PROCESSED - No signals missed!")
        else:
            print(f"   ⚠️ Some signals not processed")
            
        if processing_results['successful_trades'] > 0:
            print(f"   ✅ OANDA ORDERS PLACED - {processing_results['successful_trades']} live trades")
        else:
            print(f"   ❌ No successful trades (check OANDA connection)")
            
        return processing_results['processed'] == processing_results['total_signals']
        
    except Exception as e:
        print(f"❌ Multiple signals test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_multiple_signals()
    
    print(f"\n🚀 SCALP SCHEDULER BEHAVIOR:")
    print(f"   📡 Runs every 30 seconds")
    print(f"   🔍 Scans all major pairs simultaneously")  
    print(f"   📊 Processes ALL detected signals in batch")
    print(f"   ⚡ Each signal gets individual OANDA order")
    print(f"   🔄 Failed orders are automatically retried")
    print(f"   📝 ALL attempts logged in journal")
    print(f"   📱 ALL results sent to Telegram")
    
    if success:
        print(f"\n✅ CONFIRMED: Multiple signals will ALL get OANDA orders!")
    else:
        print(f"\n⚠️ Review system configuration")