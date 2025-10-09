#!/usr/bin/env python3
"""
Clear signals from parent directory database
"""

import sqlite3
import sys
from datetime import datetime

def main():
    try:
        # Connect to parent directory database
        conn = sqlite3.connect('signals.db')
        cursor = conn.cursor()
        
        # Check current signals count
        cursor.execute('SELECT COUNT(*) FROM signals')
        total_count = cursor.fetchone()[0]
        print(f"📊 Total signals in parent database: {total_count}")
        
        if total_count > 0:
            # Show recent signals
            try:
                cursor.execute('''
                    SELECT signal_type, symbol, created_at, confidence, setup_type 
                    FROM signals 
                    ORDER BY created_at DESC 
                    LIMIT 10
                ''')
                recent_signals = cursor.fetchall()
                
                print(f"\n📈 Recent 10 signals:")
                for i, signal in enumerate(recent_signals, 1):
                    signal_type, symbol, created_at, confidence, setup_type = signal
                    print(f"{i:2d}. {signal_type or 'N/A':5s} {symbol:8s} {created_at} {confidence:5.1f}% {setup_type or 'N/A'}")
            except Exception as e:
                print(f"Could not display recent signals: {e}")
            
            # Clear all signals
            print(f"\n🗑️  Clearing all {total_count} signals...")
            cursor.execute('DELETE FROM signals')
            deleted_count = cursor.rowcount
            
            # Reset auto-increment
            cursor.execute('DELETE FROM sqlite_sequence WHERE name="signals"')
            
            conn.commit()
            print(f"✅ Cleared {deleted_count} signals from parent database")
            print("🔄 Database reset to clean state")
        else:
            print("✅ Parent database is already empty")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    finally:
        if conn:
            conn.close()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())