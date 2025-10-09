#!/usr/bin/env python3
"""
Check Journal Database Schema and Recent Data
"""

import sqlite3

def check_journal_schema():
    print("📋 JOURNAL DATABASE SCHEMA")
    print("=" * 28)
    
    try:
        conn = sqlite3.connect('journal.db')
        cursor = conn.cursor()
        
        # Get table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print('Tables found:')
        for table in tables:
            print(f'  - {table[0]}')
        
        print()
        
        # Get schema for each table
        for table in tables:
            table_name = table[0]
            print(f'🔍 {table_name.upper()} TABLE SCHEMA:')
            cursor.execute(f'PRAGMA table_info({table_name})')
            columns = cursor.fetchall()
            
            for col in columns:
                print(f'  {col[1]} ({col[2]})')
            print()
            
            # Get recent data
            cursor.execute(f'SELECT * FROM {table_name} ORDER BY id DESC LIMIT 5')
            rows = cursor.fetchall()
            
            if rows:
                print(f'📊 Recent {table_name} data (last 5):')
                for i, row in enumerate(rows, 1):
                    print(f'  {i}. {row}')
            else:
                print(f'  No data in {table_name}')
            print('-' * 40)
        
        # Now let's look for trades from today specifically
        print("\n🎯 TODAY'S TRADES ANALYSIS:")
        print('-' * 28)
        
        # Check journal_entries for today
        cursor.execute('''
            SELECT * FROM journal_entries 
            WHERE created_at >= date('now') 
            ORDER BY created_at DESC
        ''')
        
        today_entries = cursor.fetchall()
        
        if today_entries:
            print(f"Found {len(today_entries)} journal entries from today:")
            for entry in today_entries:
                print(f"  {entry}")
        else:
            print("No journal entries from today")
        
        # Check journal_events for today  
        cursor.execute('''
            SELECT * FROM journal_events 
            WHERE created_at >= date('now') 
            ORDER BY created_at DESC
        ''')
        
        today_events = cursor.fetchall()
        
        if today_events:
            print(f"\nFound {len(today_events)} journal events from today:")
            for event in today_events:
                print(f"  {event}")
        else:
            print("\nNo journal events from today")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_journal_schema()