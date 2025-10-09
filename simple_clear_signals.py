#!/usr/bin/env python3
"""
Simple script to clear all signals
"""

import sqlite3

def main():
    try:
        # Connect to database
        conn = sqlite3.connect('signals.db')
        cursor = conn.cursor()
        
        # Count signals before
        cursor.execute('SELECT COUNT(*) FROM signals')
        before_count = cursor.fetchone()[0]
        print(f"📊 Signals before clearing: {before_count}")
        
        # Clear all signals
        cursor.execute('DELETE FROM signals')
        deleted_count = cursor.rowcount
        
        # Commit changes
        conn.commit()
        
        # Count signals after
        cursor.execute('SELECT COUNT(*) FROM signals')
        after_count = cursor.fetchone()[0]
        
        print(f"✅ Deleted {deleted_count} signals")
        print(f"📊 Signals remaining: {after_count}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    finally:
        if conn:
            conn.close()
    
    return 0

if __name__ == "__main__":
    main()