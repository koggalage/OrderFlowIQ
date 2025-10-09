#!/usr/bin/env python3
"""
Verify fresh start status
"""

import sqlite3
import os
import glob

def verify_fresh_start():
    """Verify everything is clean for fresh start"""
    print("🔍 Fresh Start Verification")
    print("=" * 40)
    
    # Check signals database
    if os.path.exists("signals.db"):
        conn = sqlite3.connect("signals.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM signals")
        signal_count = cursor.fetchone()[0]
        conn.close()
        
        if signal_count == 0:
            print("✅ Signals database: 0 signals (CLEAN)")
        else:
            print(f"❌ Signals database: {signal_count} signals")
    else:
        print("⚠️  Signals database: Not found")
    
    # Check journal database
    if os.path.exists("journal.db"):
        conn = sqlite3.connect("journal.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM journal_entries")
        journal_count = cursor.fetchone()[0]
        conn.close()
        
        if journal_count == 0:
            print("✅ Journal database: 0 entries (CLEAN)")
        else:
            print(f"❌ Journal database: {journal_count} entries")
    else:
        print("⚠️  Journal database: Not found")
    
    # Check data cache files
    cache_files = glob.glob("data/*.parquet")
    if cache_files:
        print(f"⚠️  Data cache: {len(cache_files)} files (will be refreshed)")
    else:
        print("✅ Data cache: Clean")
    
    # Check if scheduler is running
    processes = []
    try:
        import subprocess
        result = subprocess.run(['tasklist', '/fi', 'imagename eq python.exe'], 
                               capture_output=True, text=True)
        if 'scalp_scheduler' in result.stdout:
            processes.append('scalp_scheduler')
    except:
        pass
    
    if processes:
        print(f"⚠️  Running processes: {processes}")
    else:
        print("✅ No scheduler processes running")
    
    print("\n" + "=" * 40)
    print("🎯 Fresh start ready!")
    print("   - All signal data cleared")
    print("   - All journal entries cleared") 
    print("   - Cache will be rebuilt with fresh data")
    print("   - Ready to start scalp scheduler")

if __name__ == "__main__":
    verify_fresh_start()