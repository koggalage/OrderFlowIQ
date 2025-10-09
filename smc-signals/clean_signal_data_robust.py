#!/usr/bin/env python3
"""
Robust signal data cleaning script
"""
import os
import sqlite3
from pathlib import Path

def clean_signals_database_robust():
    """Clean signals database more robustly"""
    signals_db_path = Path("signals.db")
    
    if signals_db_path.exists():
        print(f"🗄️ Cleaning signals database: {signals_db_path}")
        
        try:
            conn = sqlite3.connect(signals_db_path)
            cursor = conn.cursor()
            
            # Get table count before cleaning
            try:
                cursor.execute("SELECT COUNT(*) FROM signals")
                signal_count = cursor.fetchone()[0]
                print(f"📊 Found {signal_count} existing signals")
                
                # Clear all signals
                cursor.execute("DELETE FROM signals")
                print(f"✅ Deleted all {signal_count} signals")
                
                # Try to reset auto-increment (if table exists)
                try:
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'")
                    if cursor.fetchone():
                        cursor.execute("DELETE FROM sqlite_sequence WHERE name='signals'")
                        print("✅ Reset auto-increment counter")
                except:
                    print("ℹ️ No auto-increment counter to reset")
                
            except sqlite3.OperationalError as e:
                if "no such table" in str(e):
                    print("📭 No signals table found")
                else:
                    raise
            
            conn.commit()
            conn.close()
            
        except sqlite3.Error as e:
            print(f"❌ Error cleaning signals database: {e}")
    else:
        print("📭 No signals database found")

def clean_journal_database_robust():
    """Clean journal database more robustly"""
    journal_db_path = Path("journal.db")
    
    if journal_db_path.exists():
        print(f"📔 Cleaning journal database: {journal_db_path}")
        
        try:
            conn = sqlite3.connect(journal_db_path)
            cursor = conn.cursor()
            
            # Get list of tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            print(f"📋 Found tables: {tables}")
            
            # Clean each table
            for table in tables:
                if table != 'sqlite_sequence':
                    try:
                        cursor.execute(f"SELECT COUNT(*) FROM {table}")
                        count = cursor.fetchone()[0]
                        
                        if count > 0:
                            cursor.execute(f"DELETE FROM {table}")
                            print(f"✅ Cleaned {count} records from {table}")
                        else:
                            print(f"📭 {table} was already empty")
                            
                    except sqlite3.OperationalError as e:
                        print(f"⚠️ Could not clean {table}: {e}")
            
            # Reset auto-increment counters
            try:
                cursor.execute("DELETE FROM sqlite_sequence")
                print("✅ Reset all auto-increment counters")
            except:
                print("ℹ️ No auto-increment counters to reset")
            
            conn.commit()
            conn.close()
            
        except sqlite3.Error as e:
            print(f"❌ Error cleaning journal database: {e}")
    else:
        print("📭 No journal database found")

def main():
    """Main cleaning function"""
    print("🧹 ROBUST SIGNAL DATA CLEANING")
    print("===============================")
    print()
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    print(f"📁 Working directory: {os.getcwd()}")
    print()
    
    # Clean databases
    clean_signals_database_robust()
    print()
    
    clean_journal_database_robust()
    print()
    
    print("🎉 ROBUST CLEANING COMPLETE!")
    print("=============================")
    print("✅ All previous signal data has been cleared")
    print("🚀 Ready for fresh scalping module run")

if __name__ == "__main__":
    main()