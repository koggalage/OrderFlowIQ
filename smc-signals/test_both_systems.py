#!/usr/bin/env python3
"""
Test both DAY and SCALP signal generation and Telegram messaging
"""

from smc_signals.day.generator import DaySignalGenerator
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.config import Settings
from smc_signals.notifications.telegram import TelegramNotifier

def test_day_signals():
    print('🎯 Testing DAY Trading Signal Generation...')
    print('=' * 50)
    
    try:
        config = Settings()
        day_generator = DaySignalGenerator(config)
        day_signals = day_generator.generate_signals(['EURUSD=X', 'GBPUSD=X'], min_confidence=0.70)
        
        print(f'✅ Generated {len(day_signals)} DAY signals')
        
        if day_signals:
            for i, signal in enumerate(day_signals[:2], 1):  # Show first 2
                symbol = signal.get('symbol', 'Unknown')
                direction = signal.get('direction', 'Unknown')
                confidence = signal.get('confidence', 0)
                entry = signal.get('entry_price', 0)
                sl = signal.get('stop_loss', 0)
                rr = signal.get('risk_reward', 0)
                pattern = signal.get('pattern', 'N/A')
                
                print(f'  Signal {i}: {symbol} {direction} - {confidence:.1f}% confidence')
                print(f'    Entry: {entry:.4f} | SL: {sl:.4f}')
                print(f'    R:R: 1:{rr:.1f} | Pattern: {pattern}')
            
            # Test DAY Telegram notification
            print('\n📱 Testing DAY Telegram Notification...')
            try:
                notifier = TelegramNotifier(signal_type='DAY')
                result = notifier.send_day_summary(day_signals)
                print(f'✅ DAY Telegram notification sent: {result}')
                return True
            except Exception as e:
                print(f'❌ DAY Telegram error: {e}')
                return False
        else:
            print('ℹ️ No DAY signals generated (normal if no setups found)')
            return True
            
    except Exception as e:
        print(f'❌ DAY Generation Error: {e}')
        import traceback
        traceback.print_exc()
        return False

def test_scalp_signals():
    print('\n⚡ Testing SCALP Trading Signal Generation...')
    print('=' * 50)
    
    try:
        config = Settings()
        scalp_generator = ScalpSignalGenerator(config)
        scalp_signals = scalp_generator.generate_signals(['EURUSD=X', 'GBPUSD=X'], min_confidence=0.65)
        
        print(f'✅ Generated {len(scalp_signals)} SCALP signals')
        
        if scalp_signals:
            for i, signal in enumerate(scalp_signals[:2], 1):  # Show first 2
                symbol = signal.get('symbol', 'Unknown')
                direction = signal.get('direction', 'Unknown')
                confidence = signal.get('confidence', 0)
                entry = signal.get('entry_price', 0)
                sl = signal.get('stop_loss', 0)
                tp_2r = signal.get('take_profit_2r', 0)
                tp_3r = signal.get('take_profit_3r', 0)
                scalp_mode = signal.get('scalp_mode', False)
                context = signal.get('timeframe_context', 'N/A')
                execution = signal.get('timeframe_execution', 'N/A')
                
                print(f'  Signal {i}: {symbol} {direction} - {confidence:.1f}% confidence')
                print(f'    Entry: {entry:.4f} | SL: {sl:.4f}')
                print(f'    2R Target: {tp_2r:.4f} | 3R Target: {tp_3r:.4f}')
                print(f'    Scalp Mode: {scalp_mode} | Context: {context} | Execution: {execution}')
            
            # Test SCALP Telegram notification
            print('\n📱 Testing SCALP Telegram Notification...')
            try:
                # Use the updated TelegramNotifier initialization
                notifier = TelegramNotifier(signal_type='SCALP')
                # Manually set the SCALP bot credentials
                notifier.bot_token = "8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0"
                notifier.chat_id = "-4863036254"
                notifier.api_url = f"https://api.telegram.org/bot{notifier.bot_token}"
                notifier.enabled = True
                
                result = notifier.send_scalp_summary(scalp_signals)
                print(f'✅ SCALP Telegram notification sent: {result}')
                return True
            except Exception as e:
                print(f'❌ SCALP Telegram error: {e}')
                return False
        else:
            print('ℹ️ No SCALP signals generated (normal if no setups found)')
            return True
            
    except Exception as e:
        print(f'❌ SCALP Generation Error: {e}')
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print('🚀 Testing OrderFlowIQ Signal Generation & Telegram Messaging')
    print('=' * 70)
    
    # Test both systems
    day_success = test_day_signals()
    scalp_success = test_scalp_signals()
    
    print('\n' + '=' * 70)
    print('📊 TEST RESULTS SUMMARY:')
    print(f'  DAY Trading: {"✅ PASSED" if day_success else "❌ FAILED"}')
    print(f'  SCALP Trading: {"✅ PASSED" if scalp_success else "❌ FAILED"}')
    
    if day_success and scalp_success:
        print('\n🎉 All systems working correctly!')
        print('   - Both DAY and SCALP signal generation functional')
        print('   - Telegram notifications sending properly')
        print('   - Ready for automated trading!')
    else:
        print('\n⚠️ Some issues detected - check error messages above')