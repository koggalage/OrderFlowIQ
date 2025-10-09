"""
Database migration to add SCALP signal support.
Adds new columns for signal_type, timeframe, pattern, valid_until, and setup_index.
"""
import sqlite3
from pathlib import Path
import logging

def migrate_database(db_path: str = "signals.db"):
    """Add new columns for SCALP signal support."""
    db_path = Path(db_path)
    
    if not db_path.exists():
        print(f"Database {db_path} does not exist. No migration needed.")
        return
    
    print(f"Migrating database: {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check existing columns
        cursor.execute("PRAGMA table_info(signals)")
        existing_columns = [row[1] for row in cursor.fetchall()]
        
        migrations = [
            ("signal_type", "ALTER TABLE signals ADD COLUMN signal_type TEXT DEFAULT 'swing'"),
            ("timeframe", "ALTER TABLE signals ADD COLUMN timeframe TEXT DEFAULT '15m'"),
            ("pattern", "ALTER TABLE signals ADD COLUMN pattern TEXT"),
            ("valid_until", "ALTER TABLE signals ADD COLUMN valid_until DATETIME"),
            ("setup_index", "ALTER TABLE signals ADD COLUMN setup_index INTEGER")
        ]
        
        for column_name, sql in migrations:
            if column_name not in existing_columns:
                print(f"Adding column: {column_name}")
                cursor.execute(sql)
            else:
                print(f"Column {column_name} already exists, skipping")
        
        # Update existing signals to have signal_type = 'swing'
        cursor.execute("UPDATE signals SET signal_type = 'swing' WHERE signal_type IS NULL")
        cursor.execute("UPDATE signals SET timeframe = '15m' WHERE timeframe IS NULL")
        
        conn.commit()
        print("Migration completed successfully!")
        
    except Exception as e:
        print(f"Migration failed: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_database()