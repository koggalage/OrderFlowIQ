#!/usr/bin/env python3
"""
Complete Data Wipe - Fresh Start
Comprehensive cleanup with proper database handling
"""

import os
import sqlite3
import shutil
import json
from datetime import datetime
import glob

def inspect_and_clean_database(db_path, db_name):
    """Inspect database structure and clean all tables"""
    if not os.path.exists(db_path):
        print(f"⚠️  {db_name} database not found at {db_path}")
        return 0
        
    try:
        print(f"\n🔍 Inspecting {db_name} database: {db_path}")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"   Found tables: {[table[0] for table in tables]}")
        
        total_records = 0
        
        # Process each table
        for table in tables:
            table_name = table[0]
            
            # Skip sqlite system tables
            if table_name.startswith('sqlite_'):
                continue
                
            try:
                # Get count before deletion
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                total_records += count
                
                if count > 0:
                    # Delete all records
                    cursor.execute(f"DELETE FROM {table_name}")
                    print(f"   ✅ Cleared {count} records from {table_name}")
                else:
                    print(f"   ✅ {table_name} was already empty")
                    
            except Exception as e:
                print(f"   ❌ Error processing table {table_name}: {e}")
        
        # Reset auto-increment counters if sqlite_sequence exists
        try:
            cursor.execute("DELETE FROM sqlite_sequence")
            print(f"   ✅ Reset auto-increment counters")
        except:
            # Table might not exist, which is fine
            pass
            
        # Vacuum to reclaim space
        cursor.execute("VACUUM")
        print(f"   ✅ Database vacuumed")
        
        conn.commit()
        conn.close()
        
        print(f"   ✅ {db_name} database completely cleaned ({total_records} total records cleared)")
        return total_records
        
    except Exception as e:
        print(f"   ❌ Error cleaning {db_name} database: {e}")
        return 0

def backup_before_cleanup():
    """Create backup of current data"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = f"backup_before_cleanup_{timestamp}"
    
    print(f"📦 Creating backup: {backup_dir}")
    os.makedirs(backup_dir, exist_ok=True)
    
    # Files to backup
    backup_files = [
        ('signals.db', 'Signals Database'),
        ('journal.db', 'Journal Database'), 
        ('run_logs.json', 'Run Logs'),
        ('../signals.db', 'Root Signals Database'),
        ('../journal.db', 'Root Journal Database'),
        ('../run_logs.json', 'Root Run Logs')
    ]
    
    backed_up = 0
    for file_path, description in backup_files:
        if os.path.exists(file_path):
            try:
                backup_path = os.path.join(backup_dir, os.path.basename(file_path))
                shutil.copy2(file_path, backup_path)
                print(f"   ✅ {description}: {file_path} -> {backup_path}")
                backed_up += 1
            except Exception as e:
                print(f"   ⚠️  Failed to backup {description}: {e}")
    
    return backup_dir, backed_up

def clear_all_cache_data():
    """Clear all cached data files"""
    print(f"\n🗂️  Clearing all cache data...")
    
    cache_patterns = [
        'data/*.parquet',
        '../data/*.parquet'
    ]
    
    cleared_files = []
    
    for pattern in cache_patterns:
        files = glob.glob(pattern)
        for file_path in files:
            try:
                os.remove(file_path)
                cleared_files.append(file_path)
                print(f"   ✅ Removed: {file_path}")
            except Exception as e:
                print(f"   ❌ Failed to remove {file_path}: {e}")
    
    return len(cleared_files)

def clear_all_logs():
    """Clear all log files"""
    print(f"\n📄 Clearing all log files...")
    
    log_files = [
        'run_logs.json',
        '../run_logs.json'
    ]
    
    cleared = 0
    for log_file in log_files:
        if os.path.exists(log_file):
            try:
                # Create empty log structure
                empty_logs = {
                    "runs": [],
                    "last_cleanup": datetime.now().isoformat(),
                    "total_runs": 0,
                    "note": "Fresh start - all data cleared"
                }
                
                with open(log_file, 'w') as f:
                    json.dump(empty_logs, f, indent=2)
                
                print(f"   ✅ Cleared: {log_file}")
                cleared += 1
                
            except Exception as e:
                print(f"   ❌ Failed to clear {log_file}: {e}")
    
    return cleared

def remove_backup_files():
    """Remove old backup files"""
    print(f"\n🗑️  Removing old backup files...")
    
    backup_patterns = [
        'signals.db.backup_*',
        '../signals.db.backup_*',
        'journal.db.backup_*', 
        '../journal.db.backup_*',
        '*.backup'
    ]
    
    removed = 0
    for pattern in backup_patterns:
        files = glob.glob(pattern)
        for file_path in files:
            try:
                os.remove(file_path)
                print(f"   ✅ Removed: {file_path}")
                removed += 1
            except Exception as e:
                print(f"   ❌ Failed to remove {file_path}: {e}")
    
    return removed

def verify_complete_cleanup():
    """Verify that all data has been cleared"""
    print(f"\n🔍 Verifying complete cleanup...")
    
    # Check databases
    databases = [
        ('signals.db', 'Signals'),
        ('journal.db', 'Journal'),
        ('../signals.db', 'Root Signals'),
        ('../journal.db', 'Root Journal')
    ]
    
    all_clean = True
    
    for db_path, db_name in databases:
        if os.path.exists(db_path):
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = cursor.fetchall()
                
                total_records = 0
                for table in tables:
                    table_name = table[0]
                    if not table_name.startswith('sqlite_'):
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        count = cursor.fetchone()[0]
                        total_records += count
                
                if total_records == 0:
                    print(f"   ✅ {db_name}: Clean (0 records)")
                else:
                    print(f"   ⚠️  {db_name}: Still has {total_records} records")
                    all_clean = False
                
                conn.close()
                
            except Exception as e:
                print(f"   ❌ Error checking {db_name}: {e}")
                all_clean = False
    
    # Check cache files
    cache_files = glob.glob('data/*.parquet') + glob.glob('../data/*.parquet')
    if len(cache_files) == 0:
        print(f"   ✅ Cache: Clean (0 files)")
    else:
        print(f"   ⚠️  Cache: Still has {len(cache_files)} files")
        all_clean = False
    
    return all_clean

def main():
    """Execute complete data wipe"""
    print(f"\n{'='*70}")
    print(f"🧹 COMPLETE DATA WIPE - FRESH START")
    print(f"{'='*70}")
    print(f"⚠️  This will PERMANENTLY DELETE ALL:")
    print(f"   • All trading signals")
    print(f"   • All journal entries") 
    print(f"   • All cached data")
    print(f"   • All log files")
    print(f"   • All backup files")
    print(f"\n📦 A backup will be created before deletion.")
    
    # Get confirmation
    print(f"\n⚠️  THIS ACTION CANNOT BE UNDONE!")
    confirm = input(f"Type 'DELETE ALL DATA' to proceed: ").strip()
    
    if confirm != 'DELETE ALL DATA':
        print(f"\n❌ Data wipe cancelled - confirmation not received")
        return
    
    print(f"\n🚀 Starting complete data wipe...")
    
    try:
        # Step 1: Create backup
        backup_dir, backed_up = backup_before_cleanup()
        
        # Step 2: Clean databases
        signals_cleared = inspect_and_clean_database('signals.db', 'Signals')
        journal_cleared = inspect_and_clean_database('journal.db', 'Journal')
        
        # Also clean parent directory databases
        signals_cleared += inspect_and_clean_database('../signals.db', 'Root Signals')
        journal_cleared += inspect_and_clean_database('../journal.db', 'Root Journal')
        
        # Step 3: Clear cache data
        cache_cleared = clear_all_cache_data()
        
        # Step 4: Clear logs
        logs_cleared = clear_all_logs()
        
        # Step 5: Remove old backups
        backups_removed = remove_backup_files()
        
        # Step 6: Verify cleanup
        is_clean = verify_complete_cleanup()
        
        # Summary
        print(f"\n{'='*70}")
        print(f"🎉 COMPLETE DATA WIPE FINISHED!")
        print(f"{'='*70}")
        print(f"📦 Backup created: {backup_dir} ({backed_up} files)")
        print(f"🗑️  Database records cleared: {signals_cleared + journal_cleared}")
        print(f"🗂️  Cache files cleared: {cache_cleared}")
        print(f"📄 Log files cleared: {logs_cleared}")
        print(f"🗑️  Old backups removed: {backups_removed}")
        
        if is_clean:
            print(f"\n✅ VERIFICATION: All data successfully cleared!")
            print(f"🚀 System ready for fresh start!")
        else:
            print(f"\n⚠️  VERIFICATION: Some data may remain - check manually")
            
        print(f"{'='*70}")
        
    except Exception as e:
        print(f"\n❌ Data wipe failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()