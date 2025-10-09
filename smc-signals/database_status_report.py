#!/usr/bin/env python3
"""
Database Status Report
Shows all databases in the system and their purposes
"""

import os
import sqlite3
from pathlib import Path
import json

def check_database_status():
    """Generate comprehensive database status report"""
    
    print("🗄️ DATABASE STATUS REPORT")
    print("=" * 60)
    
    # Check all locations
    locations = [
        "C:\\Users\\LENOVO\\Documents\\Codes\\OrderFlowIQ",
        "C:\\Users\\LENOVO\\Documents\\Codes\\OrderFlowIQ\\smc-signals"
    ]
    
    databases_found = []
    
    for location in locations:
        if os.path.exists(location):
            for file in os.listdir(location):
                if file.endswith('.db'):
                    db_path = os.path.join(location, file)
                    size = os.path.getsize(db_path)
                    databases_found.append({
                        'name': file,
                        'path': db_path,
                        'size': size,
                        'location': location
                    })
    
    print(f"📊 FOUND {len(databases_found)} DATABASES:")
    print("-" * 40)
    
    for db in databases_found:
        print(f"\n📁 {db['name']}")
        print(f"   📍 Location: {db['location']}")
        print(f"   💾 Size: {db['size']:,} bytes ({db['size']/1024:.1f} KB)")
        
        # Check table structure
        try:
            conn = sqlite3.connect(db['path'])
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            
            print(f"   📋 Tables: {len(tables)}")
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table[0]};")
                count = cursor.fetchone()[0]
                print(f"      • {table[0]}: {count:,} records")
                
            conn.close()
        except Exception as e:
            print(f"   ❌ Error reading database: {e}")
    
    print(f"\n" + "=" * 60)
    print(f"💡 DATABASE PURPOSES:")
    print(f"   📊 signals.db - Stores detected trading signals")
    print(f"   📔 journal.db - Tracks trade execution and results")
    
    # Check configuration
    print(f"\n🔧 CONFIGURATION:")
    try:
        from smc_signals.config import get_settings
        config = get_settings()
        print(f"   📊 Configured signals DB: {config.db_path}")
        print(f"   📔 Journal DB location: Derived from signals DB path")
    except Exception as e:
        print(f"   ❌ Could not load configuration: {e}")
    
    # Check for duplicates
    db_names = [db['name'] for db in databases_found]
    if len(db_names) != len(set(db_names)):
        print(f"\n⚠️  WARNING: Duplicate database names found!")
        duplicates = [name for name in set(db_names) if db_names.count(name) > 1]
        for dup in duplicates:
            locations = [db['location'] for db in databases_found if db['name'] == dup]
            print(f"   🔄 {dup} found in: {locations}")
    else:
        print(f"\n✅ No duplicate databases found")
    
    return databases_found

def show_database_usage():
    """Show how databases are used in the system"""
    
    print(f"\n🔄 DATABASE USAGE IN SYSTEM:")
    print("=" * 60)
    
    print(f"📊 SIGNALS DATABASE (signals.db):")
    print(f"   • Used by: ScalpSignalGenerator, DatabaseManager")
    print(f"   • Purpose: Store all detected trading signals")
    print(f"   • Tables: signals, signal_patterns, etc.")
    print(f"   • Managed by: storage/database.py")
    
    print(f"\n📔 JOURNAL DATABASE (journal.db):")
    print(f"   • Used by: JournalManager, AutoTradingManager")
    print(f"   • Purpose: Track trade execution and P&L")
    print(f"   • Tables: journal_entries, journal_events")
    print(f"   • Managed by: journal/journal_manager.py")
    
    print(f"\n🔗 DATABASE INTERACTION:")
    print(f"   1. Signal detected → saved to signals.db")
    print(f"   2. Signal executed → trade recorded in journal.db")
    print(f"   3. Trade closed → P&L updated in journal.db")
    print(f"   4. Dashboard reads from both databases")

if __name__ == "__main__":
    databases = check_database_status()
    show_database_usage()
    
    print(f"\n🎯 SUMMARY:")
    print(f"   Total databases: {len(databases)}")
    print(f"   System uses 2 separate databases for different purposes")
    print(f"   This is by design for separation of concerns")
    print(f"   ✅ Normal configuration for trading system")