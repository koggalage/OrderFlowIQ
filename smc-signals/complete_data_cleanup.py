#!/usr/bin/env python3
"""
Clear all journal and signal data
"""

import sqlite3
from pathlib import Path

def clear_database(db_path, db_name):
    """Clear all data from a database"""
    if not db_path.exists():
        print(f"❌ {db_name} not found at {db_path}")
        return
    
    print(f"📊 Clearing {db_name}...")
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print(f"Found tables: {[t[0] for t in tables]}")
    
    total_cleared = 0
    for table in tables:
        table_name = table[0]
        # Get count before clearing
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        
        if count > 0:
            print(f"  📋 Table '{table_name}': {count} records")
            # Clear the table
            cursor.execute(f"DELETE FROM {table_name}")
            total_cleared += count
        else:
            print(f"  📋 Table '{table_name}': already empty")
    
    conn.commit()
    conn.close()
    print(f"✅ Cleared {total_cleared} total records from {db_name}")

def main():
    print("🧹 Starting complete data cleanup...")
    
    # Clear signals.db in current directory
    signals_db = Path("signals.db")
    clear_database(signals_db, "signals.db (current)")
    
    # Clear journal.db in current directory
    journal_db = Path("journal.db")
    clear_database(journal_db, "journal.db (current)")
    
    # Clear parent directory databases
    parent_signals = Path("../signals.db")
    clear_database(parent_signals, "signals.db (parent)")
    
    parent_journal = Path("../journal.db")
    clear_database(parent_journal, "journal.db (parent)")
    
    print("\n🎯 Complete data cleanup finished!")
    print("✅ All signals and journal entries have been cleared")

if __name__ == "__main__":
    main()