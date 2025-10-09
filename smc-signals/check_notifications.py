#!/usr/bin/env python3
"""
Check why signal notifications aren't being received
"""

import sys
from pathlib import Path
import sqlite3

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

from smc_signals.config import Settings

def check_notification_conditions():
    """Check recent signals and notification conditions"""
    print("🔍 CHECKING SIGNAL NOTIFICATION CONDITIONS")
    print("=" * 50)
    
    config = Settings()
    
    # Connect to database
    conn = sqlite3.connect(config.db_path)
    cursor = conn.cursor()
    
    # Check recent signals that should have triggered notifications
    cursor.execute('''
        SELECT 
            symbol, direction, confidence, signal_type, 
            CASE WHEN notified_at IS NOT NULL THEN 'Yes' ELSE 'No' END as notified,
            created_at, notified_at
        FROM signals 
        WHERE confidence >= 70 
        AND created_at >= datetime('now', '-4 hours')
        ORDER BY created_at DESC 
        LIMIT 15
    ''')
    
    recent_high_conf = cursor.fetchall()
    
    print("📊 Recent high-confidence signals (70%+):")
    if recent_high_conf:
        for signal in recent_high_conf:
            symbol, direction, conf, sig_type, notified, created, notified_at = signal
            print(f"   {symbol} {direction} ({conf:.1f}%) [{sig_type}] - Notified: {notified}")
            if notified_at:
                print(f"     → Notified at: {notified_at}")
    else:
        print("   No high-confidence signals in last 4 hours")
    
    # Check all signals today
    cursor.execute('''
        SELECT COUNT(*) as total,
               SUM(CASE WHEN confidence >= 70 THEN 1 ELSE 0 END) as high_conf,
               SUM(CASE WHEN notified_at IS NOT NULL THEN 1 ELSE 0 END) as notified
        FROM signals 
        WHERE created_at >= datetime('now', 'start of day')
    ''')
    
    today_stats = cursor.fetchone()
    total, high_conf, notified = today_stats
    
    print(f"\n📅 Today's signals:")
    print(f"   Total signals: {total}")
    print(f"   High confidence (70%+): {high_conf}")
    print(f"   Actually notified: {notified}")
    
    # Check the most recent signals of any confidence
    cursor.execute('''
        SELECT 
            symbol, direction, confidence, signal_type, 
            CASE WHEN notified_at IS NOT NULL THEN 'Yes' ELSE 'No' END as notified,
            created_at
        FROM signals 
        ORDER BY created_at DESC 
        LIMIT 5
    ''')
    
    latest_signals = cursor.fetchall()
    
    print(f"\n🔄 Latest signals (any confidence):")
    for signal in latest_signals:
        symbol, direction, conf, sig_type, notified, created = signal
        print(f"   {symbol} {direction} ({conf:.1f}%) [{sig_type}] - Notified: {notified}")
        print(f"     → Created: {created}")
    
    conn.close()
    
    print(f"\n🎯 Notification triggers when:")
    print(f"   ✅ Signal confidence >= 70%")
    print(f"   ✅ Signal successfully saved to database")
    print(f"   ✅ Telegram enabled: {config.telegram_enabled}")
    print(f"   ✅ Recipients configured: {bool(config.telegram_recipients)}")
    
    return high_conf, notified

def generate_test_signal():
    """Generate and save a test signal to trigger notification"""
    print("\n🧪 GENERATING TEST SIGNAL FOR NOTIFICATION...")
    try:
        from smc_signals.scalp.generator import ScalpSignalGenerator
        from smc_signals.storage.database import DatabaseManager
        
        config = Settings()
        generator = ScalpSignalGenerator(config)
        db = DatabaseManager(Path(config.db_path))
        
        # Generate signals
        signals = generator.generate_signals(['EURUSD=X'], min_confidence=0.1)
        
        if signals:
            # Force high confidence to trigger notification
            test_signal = signals[0].copy()
            test_signal['confidence'] = 85.0  # High confidence
            test_signal['signal_id'] = f"test_notification_{int(time.time())}"
            
            print(f"📊 Test signal: {test_signal['symbol']} {test_signal['direction']} @ {test_signal['confidence']}%")
            
            # Save to database (should trigger notification)
            signal_ids = db.save_signals([test_signal])
            
            if signal_ids:
                print(f"✅ Test signal saved with ID: {signal_ids[0]}")
                print("   If notification system is working, you should receive a Telegram message now!")
                return True
            else:
                print("❌ Test signal not saved (might be duplicate)")
                return False
        else:
            print("❌ Could not generate test signal")
            return False
            
    except Exception as e:
        print(f"❌ Test signal generation failed: {e}")
        return False

def main():
    """Main diagnostic function"""
    import time
    
    high_conf, notified = check_notification_conditions()
    
    print("\n" + "=" * 50)
    print("💡 POSSIBLE REASONS FOR MISSING NOTIFICATIONS:")
    print("=" * 50)
    
    if high_conf == 0:
        print("1. ⚠️  No high-confidence signals generated recently")
        print("   → Signals need 70%+ confidence to trigger notifications")
        print("   → Current signals may be below threshold")
    
    if high_conf > 0 and notified == 0:
        print("1. ❌ High-confidence signals exist but none were notified")
        print("   → Check notification module functionality")
        print("   → Database notification system may have failed")
    
    if notified > 0:
        print("1. ✅ Some notifications were sent")
        print("   → Check your Telegram app")
        print("   → Look in OrderFlowIQ group chat")
        print("   → Check if notifications are muted")
    
    print("\n🔧 TROUBLESHOOTING STEPS:")
    print("1. Check the OrderFlowIQ Telegram group")
    print("2. Look for any muted notifications")
    print("3. Verify you received the test message")
    print("4. Generate a test signal to trigger notification")
    
    # Ask if user wants to generate test signal
    print(f"\n📤 Ready to send test notification signal...")
    time.sleep(2)
    generate_test_signal()

if __name__ == "__main__":
    import time
    main()