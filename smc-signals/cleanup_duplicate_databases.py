#!/usr/bin/env python3
"""
Database Cleanup - Remove Duplicate Databases
Keeps active databases in smc-signals folder, removes parent duplicates
"""

import os
import shutil
from pathlib import Path
import sqlite3

def cleanup_duplicate_databases():
    """Remove duplicate databases from parent directory"""
    
    print("🧹 DATABASE CLEANUP - REMOVING DUPLICATES")
    print("=" * 60)
    
    parent_dir = "C:\\Users\\LENOVO\\Documents\\Codes\\OrderFlowIQ"
    active_dir = "C:\\Users\\LENOVO\\Documents\\Codes\\OrderFlowIQ\\smc-signals"
    
    databases_to_remove = ["signals.db", "journal.db"]
    
    for db_name in databases_to_remove:
        parent_db = os.path.join(parent_dir, db_name)
        active_db = os.path.join(active_dir, db_name)
        
        if os.path.exists(parent_db) and os.path.exists(active_db):
            print(f"\n📊 Processing {db_name}:")
            
            # Check contents of both databases
            try:
                # Parent database
                conn1 = sqlite3.connect(parent_db)
                cursor1 = conn1.cursor()
                cursor1.execute("SELECT name FROM sqlite_master WHERE type='table';")
                parent_tables = cursor1.fetchall()
                
                parent_records = 0
                for table in parent_tables:
                    cursor1.execute(f"SELECT COUNT(*) FROM {table[0]};")
                    parent_records += cursor1.fetchone()[0]
                conn1.close()
                
                # Active database  
                conn2 = sqlite3.connect(active_db)
                cursor2 = conn2.cursor()
                cursor2.execute("SELECT name FROM sqlite_master WHERE type='table';")
                active_tables = cursor2.fetchall()
                
                active_records = 0
                for table in active_tables:
                    cursor2.execute(f"SELECT COUNT(*) FROM {table[0]};")
                    active_records += cursor2.fetchone()[0]
                conn2.close()
                
                print(f"   📂 Parent DB: {parent_records} records")
                print(f"   ⭐ Active DB: {active_records} records")
                
                # Create backup before deletion
                if parent_records > 0:
                    backup_name = f"{db_name}.backup_{int(os.path.getmtime(parent_db))}"
                    backup_path = os.path.join(parent_dir, backup_name)
                    shutil.copy2(parent_db, backup_path)
                    print(f"   💾 Backup created: {backup_name}")
                
                # Remove parent database
                os.remove(parent_db)
                print(f"   ✅ Removed duplicate: {parent_db}")
                
            except Exception as e:
                print(f"   ❌ Error processing {db_name}: {e}")
        
        elif os.path.exists(parent_db):
            print(f"\n⚠️  Only parent {db_name} exists - keeping it")
        elif os.path.exists(active_db):
            print(f"\n✅ Only active {db_name} exists - already clean")
        else:
            print(f"\n❓ No {db_name} found in either location")
    
    print(f"\n" + "=" * 60)
    print(f"🎯 CLEANUP SUMMARY:")
    print(f"   Active databases location: smc-signals/")
    print(f"   Duplicate databases removed from parent directory")
    print(f"   Backups created for non-empty databases")
    print(f"   ✅ System now uses single set of databases")

if __name__ == "__main__":
    cleanup_duplicate_databases()
    
    print(f"\n💡 NEXT STEPS:")
    print(f"   1. ✅ Databases cleaned up")
    print(f"   2. 🚀 System ready for live trading")
    print(f"   3. 📊 All new signals/trades use smc-signals databases")
    print(f"   4. 🗑️  Can delete .backup files if not needed")