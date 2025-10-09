#!/usr/bin/env python3
"""
Force Clean Databases - Manual Table Cleanup
Direct table-by-table cleanup without transactions
"""

import sqlite3
import os

def force_clean_database(db_path, db_name):
    """Force clean database with individual operations"""
    if not os.path.exists(db_path):
        print(f"⚠️  {db_name} not found: {db_path}")
        return 0
    
    print(f"\n🔧 Force cleaning {db_name}: {db_path}")
    
    try:
        total_cleared = 0
        
        # Open connection
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        for table in tables:
            table_name = table[0]
            
            if table_name.startswith('sqlite_'):
                continue
                
            try:
                # Get count
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                
                if count > 0:
                    # Delete all records
                    cursor.execute(f"DELETE FROM {table_name}")
                    conn.commit()  # Commit immediately
                    print(f"   ✅ Cleared {count} records from {table_name}")
                    total_cleared += count
                else:
                    print(f"   ✅ {table_name} already empty")
                    
            except Exception as e:
                print(f"   ❌ Error with {table_name}: {e}")
        
        # Reset sequences in separate operation
        try:
            cursor.execute("DELETE FROM sqlite_sequence")
            conn.commit()
            print(f"   ✅ Reset auto-increment counters")
        except:
            print(f"   ℹ️  No auto-increment counters to reset")
        
        conn.close()
        
        # Vacuum in separate connection
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("VACUUM")
            conn.close()
            print(f"   ✅ Database vacuumed")
        except Exception as e:
            print(f"   ⚠️  Vacuum failed: {e}")
        
        print(f"   ✅ {db_name} force cleaned: {total_cleared} total records")
        return total_cleared
        
    except Exception as e:
        print(f"   ❌ Force clean failed for {db_name}: {e}")
        return 0

def verify_cleanup():
    """Final verification"""
    print(f"\n🔍 Final verification...")
    
    databases = [
        ('signals.db', 'Local Signals'),
        ('journal.db', 'Local Journal'),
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
                
                total = 0
                for table in tables:
                    table_name = table[0]
                    if not table_name.startswith('sqlite_'):
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        count = cursor.fetchone()[0]
                        total += count
                        if count > 0:
                            print(f"      {table_name}: {count} records")
                
                conn.close()
                
                if total == 0:
                    print(f"   ✅ {db_name}: CLEAN")
                else:
                    print(f"   ❌ {db_name}: {total} records remain")
                    all_clean = False
                    
            except Exception as e:
                print(f"   ❌ Error checking {db_name}: {e}")
                all_clean = False
        else:
            print(f"   ✅ {db_name}: Not found (clean)")
    
    return all_clean

def main():
    """Force clean all databases"""
    print(f"\n{'='*60}")
    print(f"🔧 FORCE DATABASE CLEANUP")
    print(f"{'='*60}")
    
    # Clean all databases
    signals_cleared = force_clean_database('signals.db', 'Signals DB')
    journal_cleared = force_clean_database('journal.db', 'Journal DB')
    
    # Also clean parent directory
    signals_cleared += force_clean_database('../signals.db', 'Root Signals DB')
    journal_cleared += force_clean_database('../journal.db', 'Root Journal DB')
    
    # Verify
    is_clean = verify_cleanup()
    
    print(f"\n{'='*60}")
    print(f"🎯 FORCE CLEANUP COMPLETE")
    print(f"{'='*60}")
    print(f"🗑️  Total records cleared: {signals_cleared + journal_cleared}")
    
    if is_clean:
        print(f"✅ ALL DATABASES ARE NOW CLEAN!")
        print(f"🚀 Ready for fresh start!")
    else:
        print(f"⚠️  Some data may still remain")
        print(f"💡 Try running this script again or check manually")
    
    print(f"{'='*60}")

if __name__ == "__main__":
    main()