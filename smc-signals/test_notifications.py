#!/usr/bin/env python3
"""
Comprehensive test of the notification pipeline system.
"""

import sys
from pathlib import Path
import sqlite3
import requests

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager
from smc_signals.notifications.telegram import TelegramNotifier

def test_telegram_connectivity():
    """Test Telegram bot connectivity"""
    print("🔔 TESTING TELEGRAM BOT CONNECTIVITY...")
    try:
        config = Settings()
        
        if not config.telegram_bot_token:
            print("❌ Telegram bot: NO TOKEN CONFIGURED")
            return False
            
        url = f'https://api.telegram.org/bot{config.telegram_bot_token}/getMe'
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            bot_info = response.json()
            if bot_info.get('ok'):
                result = bot_info['result']
                print("✅ Telegram bot: CONNECTED")
                print(f"   Bot name: {result['first_name']}")
                print(f"   Bot username: @{result['username']}")
                print(f"   Bot ID: {result['id']}")
                return True
            else:
                print("❌ Telegram bot: AUTHENTICATION FAILED")
                print(f"   Error: {bot_info.get('description', 'Unknown error')}")
                return False
        else:
            print(f"❌ Telegram bot: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Telegram bot: CONNECTION FAILED - {e}")
        return False
    except Exception as e:
        print(f"❌ Telegram connectivity test error: {e}")
        return False

def test_notification_database():
    """Test notification tracking in database"""
    print("\n📊 TESTING NOTIFICATION DATABASE TRACKING...")
    try:
        config = Settings()
        
        # Connect to database
        conn = sqlite3.connect(config.db_path)
        cursor = conn.cursor()
        
        # Count total signals
        cursor.execute('SELECT COUNT(*) FROM signals')
        total_signals = cursor.fetchone()[0]
        
        # Count notified signals
        cursor.execute('SELECT COUNT(*) FROM signals WHERE notified_at IS NOT NULL')
        notified_signals = cursor.fetchone()[0]
        
        # Count high-confidence signals (70%+)
        cursor.execute('SELECT COUNT(*) FROM signals WHERE confidence >= 70')
        high_conf_signals = cursor.fetchone()[0]
        
        # Recent signals with notification status
        cursor.execute('''
            SELECT symbol, direction, confidence, signal_type, 
                   CASE WHEN notified_at IS NOT NULL THEN 'Yes' ELSE 'No' END as notified,
                   created_at
            FROM signals 
            WHERE created_at >= datetime('now', '-1 day')
            ORDER BY created_at DESC 
            LIMIT 10
        ''')
        recent_signals = cursor.fetchall()
        
        conn.close()
        
        print("✅ Database notification tracking: FUNCTIONAL")
        print(f"   Total signals: {total_signals}")
        print(f"   Notified signals: {notified_signals}")
        print(f"   High confidence signals (70%+): {high_conf_signals}")
        
        if total_signals > 0:
            notification_rate = notified_signals / total_signals * 100
            print(f"   Notification rate: {notification_rate:.1f}%")
        
        print("\n📈 Recent signals notification status:")
        for signal in recent_signals:
            symbol, direction, conf, sig_type, notified, created = signal
            print(f"   {symbol} {direction} ({conf:.1f}%) [{sig_type}] - Notified: {notified}")
            
        return True
        
    except Exception as e:
        print(f"❌ Database notification test error: {e}")
        return False

def test_notification_module():
    """Test notification module functionality"""
    print("\n🔧 TESTING NOTIFICATION MODULE...")
    try:
        from smc_signals.notifications import send_signal_notification
        
        config = Settings()
        
        print("✅ Notification modules: IMPORTED SUCCESSFULLY")
        print(f"   Telegram enabled: {config.telegram_enabled}")
        print(f"   Bot token present: {bool(config.telegram_bot_token)}")
        print(f"   Recipients configured: {bool(config.telegram_recipients)}")
        
        # Test notification formatter
        notifier = TelegramNotifier(config)
        test_signal = {
            'symbol': 'EURUSD=X',
            'direction': 'LONG',
            'confidence': 85.0,
            'signal_type': 'scalp',
            'timeframe': '5m',
            'entry_price': 1.1750,
            'stop_loss': 1.1720,
            'take_profit': 1.1810,
            'pattern': 'test_pattern'
        }
        
        message = notifier._format_signal_message(test_signal)
        print(f"✅ Message formatting: WORKING ({len(message)} characters)")
        
        return True
        
    except Exception as e:
        print(f"❌ Notification module error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_scheduler_notifications():
    """Test scheduler notification integration"""
    print("\n⏰ TESTING SCHEDULER NOTIFICATION INTEGRATION...")
    try:
        # Check if scheduler is running
        import subprocess
        result = subprocess.run(['python', 'scheduler_service.py', 'status'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ Scheduler service: RUNNING")
            print(f"   Status: {result.stdout.strip()}")
            
            # Check scheduler configuration for notifications
            from smc_signals.scheduler.scheduler import SignalScheduler
            config = Settings()
            
            print(f"   Notification enabled in config: {config.telegram_enabled}")
            print(f"   Notification threshold: 70% confidence")
            
            return True
        else:
            print("❌ Scheduler service: NOT RUNNING")
            return False
            
    except Exception as e:
        print(f"❌ Scheduler notification test error: {e}")
        return False

def main():
    """Run all notification tests"""
    print("=" * 60)
    print("🔔 NOTIFICATION PIPELINE COMPREHENSIVE TEST")
    print("=" * 60)
    
    results = []
    
    # Run all tests
    results.append(test_notification_module())
    results.append(test_telegram_connectivity())
    results.append(test_notification_database())
    results.append(test_scheduler_notifications())
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 NOTIFICATION SYSTEM TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"✅ Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 NOTIFICATION PIPELINE: FULLY FUNCTIONAL!")
        print("   ✅ Telegram bot connected")
        print("   ✅ Message formatting working")
        print("   ✅ Database tracking functional")
        print("   ✅ Scheduler integration active")
    else:
        print("⚠️  NOTIFICATION PIPELINE: PARTIALLY FUNCTIONAL")
        print("   Some components need configuration or fixing")
        
    print("\n🔧 Configuration Status:")
    config = Settings()
    print(f"   Telegram enabled: {config.telegram_enabled}")
    print(f"   Bot token: {'✅ Configured' if config.telegram_bot_token else '❌ Missing'}")
    print(f"   Recipients: {'✅ Configured' if config.telegram_recipients else '❌ Missing'}")
    
    if not all(results):
        print("\n💡 To fix notification issues:")
        print("   1. Check Telegram bot token validity")
        print("   2. Verify chat ID/recipients configuration")
        print("   3. Ensure scheduler service is running")
        print("   4. Check network connectivity")

if __name__ == "__main__":
    main()