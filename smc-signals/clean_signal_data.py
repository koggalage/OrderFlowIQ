#!/usr/bin/env python3
"""
Clean all previous signal data for fresh scalping module run
"""
import os
import sqlite3
from pathlib import Path

def clean_signals_database():
    """Clean signals.db database"""
    signals_db_path = Path("signals.db")
    
    if signals_db_path.exists():
        print(f"🗄️ Cleaning signals database: {signals_db_path}")
        
        try:
            conn = sqlite3.connect(signals_db_path)
            cursor = conn.cursor()
            
            # Get table count before cleaning
            cursor.execute("SELECT COUNT(*) FROM signals")
            signal_count = cursor.fetchone()[0]
            print(f"📊 Found {signal_count} existing signals")
            
            # Clear all signals
            cursor.execute("DELETE FROM signals")
            
            # Reset auto-increment
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='signals'")
            
            conn.commit()
            conn.close()
            
            print(f"✅ Cleaned {signal_count} signals from database")
            
        except sqlite3.Error as e:
            print(f"❌ Error cleaning signals database: {e}")
    else:
        print("📭 No signals database found")

def clean_journal_database():
    """Clean journal.db database"""
    journal_db_path = Path("journal.db")
    
    if journal_db_path.exists():
        print(f"📔 Cleaning journal database: {journal_db_path}")
        
        try:
            conn = sqlite3.connect(journal_db_path)
            cursor = conn.cursor()
            
            # Check if tables exist and get counts
            try:
                cursor.execute("SELECT COUNT(*) FROM journal_entries")
                entry_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM journal_events")
                event_count = cursor.fetchone()[0]
                
                print(f"📊 Found {entry_count} journal entries and {event_count} events")
                
                # Clear all journal data
                cursor.execute("DELETE FROM journal_entries")
                cursor.execute("DELETE FROM journal_events")
                
                # Reset auto-increment
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='journal_entries'")
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='journal_events'")
                
                conn.commit()
                
                print(f"✅ Cleaned {entry_count} journal entries and {event_count} events")
                
            except sqlite3.OperationalError:
                print("📭 No journal tables found or empty database")
                
            conn.close()
            
        except sqlite3.Error as e:
            print(f"❌ Error cleaning journal database: {e}")
    else:
        print("📭 No journal database found")

def clean_log_files():
    """Clean log files"""
    log_files = ["run_logs.json"]
    
    for log_file in log_files:
        log_path = Path(log_file)
        if log_path.exists():
            print(f"📋 Cleaning log file: {log_file}")
            try:
                # Reset run logs to empty list
                with open(log_path, 'w') as f:
                    f.write('[]')
                print(f"✅ Cleaned {log_file}")
            except Exception as e:
                print(f"❌ Error cleaning {log_file}: {e}")
        else:
            print(f"📭 No {log_file} found")

def clean_pid_files():
    """Clean PID files from previous runs"""
    pid_files = ["scheduler_service.pid"]
    
    for pid_file in pid_files:
        pid_path = Path(pid_file)
        if pid_path.exists():
            print(f"🔧 Removing PID file: {pid_file}")
            try:
                pid_path.unlink()
                print(f"✅ Removed {pid_file}")
            except Exception as e:
                print(f"❌ Error removing {pid_file}: {e}")

def main():
    """Main cleaning function"""
    print("🧹 CLEANING ALL PREVIOUS SIGNAL DATA")
    print("=====================================")
    print()
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    print(f"📁 Working directory: {os.getcwd()}")
    print()
    
    # Clean databases
    clean_signals_database()
    print()
    
    clean_journal_database()
    print()
    
    # Clean log files
    clean_log_files()
    print()
    
    # Clean PID files
    clean_pid_files()
    print()
    
    print("🎉 DATA CLEANING COMPLETE!")
    print("===========================")
    print("✅ All previous signal data has been cleared")
    print("🚀 Ready for fresh scalping module run")
    print()
    print("Next steps:")
    print("1. Start scalp scheduler: python scalp_scheduler.py")
    print("2. Start dashboard: streamlit run streamlit_app.py")

if __name__ == "__main__":
    main()