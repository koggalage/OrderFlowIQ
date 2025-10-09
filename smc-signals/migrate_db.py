"""Database migration script to add enhanced risk management columns."""

import sqlite3
from pathlib import Path
from smc_signals.config import get_settings

def migrate_database():
    """Add new columns to existing signals table."""
    settings = get_settings()
    db_path = settings.get_db_path()
    
    if not db_path.exists():
        print("Database doesn't exist yet. No migration needed.")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get existing column names
    cursor.execute("PRAGMA table_info(signals)")
    existing_columns = [column[1] for column in cursor.fetchall()]
    
    # Define new columns to add
    new_columns = [
        ("sl_pips", "REAL DEFAULT 0"),
        ("tp_pips", "REAL DEFAULT 0"),
        ("breakeven_win_rate", "REAL DEFAULT 0.5"),
        ("risk_percentage", "REAL DEFAULT 0"),
        ("reward_percentage", "REAL DEFAULT 0"),
        ("entry_reason", "TEXT DEFAULT ''"),
        ("sl_reason", "TEXT DEFAULT ''"),
        ("tp_reason", "TEXT DEFAULT ''"),
        # SCALP pipeline columns
        ("signal_type", "TEXT DEFAULT 'SWING'"),
        ("timeframe", "TEXT DEFAULT '15min'"),
        ("pattern", "TEXT DEFAULT ''"),
        ("valid_until", "TIMESTAMP"),
        ("setup_index", "INTEGER DEFAULT 0")
    ]
    
    # Add missing columns
    for column_name, column_def in new_columns:
        if column_name not in existing_columns:
            try:
                cursor.execute(f"ALTER TABLE signals ADD COLUMN {column_name} {column_def}")
                print(f"Added column: {column_name}")
            except sqlite3.Error as e:
                print(f"Error adding column {column_name}: {e}")
    
    conn.commit()
    conn.close()
    print("Database migration completed.")

if __name__ == "__main__":
    migrate_database()