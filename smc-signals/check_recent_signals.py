#!/usr/bin/env python3
"""Quick script to check recent signals in database"""

from smc_signals.storage.database import DatabaseManager
from datetime import datetime, timedelta

def main():
    db = DatabaseManager()
    
    # Get all signals from today
    signals = db.get_signals(days_back=1)
    print(f"📊 Total signals today: {len(signals)}")
    
    # Check for SCALP signals
    scalp_signals = [s for s in signals if s.get('signal_type', '').upper() == 'SCALP']
    print(f"⚡ SCALP signals: {len(scalp_signals)}")
    
    # Check for DAY signals  
    day_signals = [s for s in signals if s.get('signal_type', '').upper() == 'DAY']
    print(f"🎯 DAY signals: {len(day_signals)}")
    
    # Check for SWING signals
    swing_signals = [s for s in signals if s.get('signal_type', '').upper() == 'SWING']
    print(f"📈 SWING signals: {len(swing_signals)}")
    
    print("\n🕐 RECENT SIGNALS (last 10):")
    print("-" * 50)
    
    # Sort by created_at and show last 10
    recent_signals = sorted(signals, key=lambda x: x['created_at'])[-10:]
    
    for signal in recent_signals:
        created_at = signal['created_at']
        signal_type = signal.get('signal_type', 'unknown').upper()
        symbol = signal['symbol']
        direction = signal['direction']
        confidence = signal['confidence']
        
        print(f"{created_at} | {signal_type:5} | {symbol:8} {direction:5} | {confidence:.1f}%")
    
    # Check for very recent signals (last hour)
    now = datetime.now()
    one_hour_ago = now - timedelta(hours=1)
    
    very_recent = []
    for signal in signals:
        try:
            signal_time = datetime.fromisoformat(signal['created_at'].replace('Z', '+00:00')).replace(tzinfo=None)
            if signal_time > one_hour_ago:
                very_recent.append(signal)
        except:
            pass
    
    print(f"\n⏰ SIGNALS IN LAST HOUR: {len(very_recent)}")
    for signal in very_recent:
        signal_type = signal.get('signal_type', 'unknown').upper()
        symbol = signal['symbol']
        direction = signal['direction']
        print(f"  🔸 {signal_type} {symbol} {direction}")

if __name__ == "__main__":
    main()