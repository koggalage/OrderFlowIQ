#!/usr/bin/env python3
"""
Check database schema and clear signals
"""

import sqlite3
import sys
from datetime import datetime

def main():
    try:
        # Connect to database
        conn = sqlite3.connect('signals.db')
        cursor = conn.cursor()
        
        # Check table schema
        cursor.execute("PRAGMA table_info(signals)")
        columns = cursor.fetchall()
        print("📋 Database schema:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")
        
        # Check current signals count
        cursor.execute('SELECT COUNT(*) FROM signals')
        total_count = cursor.fetchone()[0]
        print(f"\n📊 Total signals in database: {total_count}")
        
        if total_count > 0:
            # Get first few signals to see structure
            cursor.execute('SELECT * FROM signals LIMIT 5')
            signals = cursor.fetchall()
            print(f"\n📈 Sample signals:")
            for i, signal in enumerate(signals, 1):
                print(f"{i}. {signal}")
            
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
        else:
            print("✅ Database is already empty")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    finally:
        if conn:
            conn.close()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())