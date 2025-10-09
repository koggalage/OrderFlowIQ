#!/usr/bin/env python3
"""
Force clear all signals
"""

import sqlite3
import os

def force_clear_signals():
    """Force clear all signals from database"""
    db_path = "signals.db"
    
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Get count before clearing
            cursor.execute("SELECT COUNT(*) FROM signals")
            signal_count = cursor.fetchone()[0]
            print(f"Found {signal_count} signals to clear")
            
            # Clear all signals
            cursor.execute("DELETE FROM signals")
            
            # Try to reset auto-increment counter if it exists
            try:
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='signals'")
            except:
                pass  # Table might not exist, that's ok
            
            conn.commit()
            
            # Verify clearing
            cursor.execute("SELECT COUNT(*) FROM signals")
            remaining = cursor.fetchone()[0]
            
            conn.close()
            
            print(f"✅ Cleared {signal_count} signals")
            print(f"✅ Remaining signals: {remaining}")
            
            return signal_count
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return 0
    else:
        print("❌ Database not found")
        return 0

if __name__ == "__main__":
    force_clear_signals()