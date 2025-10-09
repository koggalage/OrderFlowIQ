#!/usr/bin/env python3
"""
Clear old SCALP signals from the database
"""

import sqlite3
import sys
from datetime import datetime

def main():
    try:
        # Connect to database
        conn = sqlite3.connect('signals.db')
        cursor = conn.cursor()
        
        # Check current signals
        cursor.execute('SELECT COUNT(*) FROM signals')
        total_count = cursor.fetchone()[0]
        print(f"📊 Total signals in database: {total_count}")
        
        # Check SCALP signals specifically
        cursor.execute('SELECT COUNT(*) FROM signals WHERE signal_type = ?', ('SCALP',))
        scalp_count = cursor.fetchone()[0]
        print(f"🎯 SCALP signals: {scalp_count}")
        
        # Show recent signals
        cursor.execute('''
            SELECT signal_type, symbol, timestamp, confidence, signal_strength 
            FROM signals 
            ORDER BY timestamp DESC 
            LIMIT 10
        ''')
        recent_signals = cursor.fetchall()
        
        print(f"\n📈 Recent 10 signals:")
        for i, signal in enumerate(recent_signals, 1):
            signal_type, symbol, timestamp, confidence, strength = signal
            dt = datetime.fromtimestamp(timestamp)
            print(f"{i:2d}. {signal_type:5s} {symbol:8s} {dt.strftime('%H:%M:%S')} {confidence:5.0f}% {strength}")
        
        # Ask for confirmation to clear
        print(f"\n🗑️  Do you want to clear all {total_count} signals? (y/N): ", end="")
        response = input().strip().lower()
        
        if response == 'y':
            # Clear all signals
            cursor.execute('DELETE FROM signals')
            deleted_count = cursor.rowcount
            
            # Reset auto-increment
            cursor.execute('DELETE FROM sqlite_sequence WHERE name="signals"')
            
            conn.commit()
            print(f"✅ Cleared {deleted_count} signals from database")
            print("🔄 Database reset to clean state")
        else:
            print("❌ No signals cleared")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    finally:
        if conn:
            conn.close()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())