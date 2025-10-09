#!/usr/bin/env python3
"""
Clear All Signal Data - Fresh Start
Comprehensive cleanup of all trading data
"""

import os
import sqlite3
import shutil
from datetime import datetime
import glob

def clear_signal_database():
    """Clear the signals database"""
    db_path = "signals.db"
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Get count before clearing
            cursor.execute("SELECT COUNT(*) FROM signals")
            signal_count = cursor.fetchone()[0]
            
            # Clear all signals
            cursor.execute("DELETE FROM signals")
            
            # Reset auto-increment counter
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='signals'")
            
            conn.commit()
            conn.close()
            
            print(f"✅ Cleared {signal_count} signals from database")
            return signal_count
        except Exception as e:
            print(f"❌ Error clearing signals database: {e}")
            return 0
    else:
        print("⚠️  Signals database not found")
        return 0

def clear_journal_database():
    """Clear the journal database"""
    db_path = "journal.db"
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Get count before clearing
            cursor.execute("SELECT COUNT(*) FROM journal_entries")
            journal_count = cursor.fetchone()[0]
            
            # Clear all journal entries
            cursor.execute("DELETE FROM journal_entries")
            
            # Reset auto-increment counter
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='journal_entries'")
            
            conn.commit()
            conn.close()
            
            print(f"✅ Cleared {journal_count} journal entries from database")
            return journal_count
        except Exception as e:
            print(f"❌ Error clearing journal database: {e}")
            return 0
    else:
        print("⚠️  Journal database not found")
        return 0

def clear_cache_files():
    """Clear cached data files"""
    cache_patterns = [
        "data/*.parquet",
        "data/*.csv", 
        "*.cache",
        "*.tmp"
    ]
    
    cleared_files = []
    
    for pattern in cache_patterns:
        files = glob.glob(pattern)
        for file in files:
            try:
                os.remove(file)
                cleared_files.append(file)
            except Exception as e:
                print(f"❌ Error removing {file}: {e}")
    
    if cleared_files:
        print(f"✅ Cleared {len(cleared_files)} cache files:")
        for file in cleared_files:
            print(f"   - {file}")
    else:
        print("⚠️  No cache files found")
    
    return len(cleared_files)

def clear_log_files():
    """Clear log files"""
    log_patterns = [
        "*.log",
        "run_logs.json",
        "logs/*.log"
    ]
    
    cleared_logs = []
    
    for pattern in log_patterns:
        files = glob.glob(pattern)
        for file in files:
            try:
                if os.path.getsize(file) > 0:
                    # Backup large logs instead of deleting
                    backup_name = f"{file}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    shutil.move(file, backup_name)
                    # Create empty file
                    open(file, 'w').close()
                    cleared_logs.append(f"{file} -> {backup_name}")
                else:
                    os.remove(file)
                    cleared_logs.append(file)
            except Exception as e:
                print(f"❌ Error clearing {file}: {e}")
    
    if cleared_logs:
        print(f"✅ Cleared {len(cleared_logs)} log files:")
        for file in cleared_logs:
            print(f"   - {file}")
    else:
        print("⚠️  No log files found")
    
    return len(cleared_logs)

def verify_cleanup():
    """Verify that data has been cleared"""
    print("\n🔍 Verifying cleanup...")
    
    # Check signals database
    if os.path.exists("signals.db"):
        conn = sqlite3.connect("signals.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM signals")
        signal_count = cursor.fetchone()[0]
        conn.close()
        
        if signal_count == 0:
            print("✅ Signals database is clean (0 signals)")
        else:
            print(f"❌ Signals database still has {signal_count} signals")
    else:
        print("✅ Signals database removed")
    
    # Check journal database
    if os.path.exists("journal.db"):
        conn = sqlite3.connect("journal.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM journal_entries")
        journal_count = cursor.fetchone()[0]
        conn.close()
        
        if journal_count == 0:
            print("✅ Journal database is clean (0 entries)")
        else:
            print(f"❌ Journal database still has {journal_count} entries")
    else:
        print("✅ Journal database removed")
    
    # Check data directory
    data_files = glob.glob("data/*.parquet")
    if data_files:
        print(f"⚠️  {len(data_files)} cached data files remain")
    else:
        print("✅ Data cache is clean")

def main():
    """Main cleanup function"""
    print("🧹 Starting Fresh Signal Data Cleanup")
    print("=" * 50)
    
    # Change to correct directory
    os.chdir("C:\\Users\\LENOVO\\Documents\\Codes\\OrderFlowIQ\\smc-signals")
    print(f"Working directory: {os.getcwd()}")
    
    # Clear all data
    signal_count = clear_signal_database()
    journal_count = clear_journal_database()
    cache_count = clear_cache_files()
    log_count = clear_log_files()
    
    # Verify cleanup
    verify_cleanup()
    
    print("\n" + "=" * 50)
    print("🎉 Fresh Start Cleanup Complete!")
    print(f"   📊 {signal_count} signals cleared")
    print(f"   📝 {journal_count} journal entries cleared")
    print(f"   💾 {cache_count} cache files cleared")
    print(f"   📋 {log_count} log files cleared")
    print("\n✅ Ready for fresh scalping signals!")

if __name__ == "__main__":
    main()