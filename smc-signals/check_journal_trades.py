#!/usr/bin/env python3
"""
Check Journal Database for Recent Trades
"""

import sqlite3
from datetime import datetime, timedelta
import json

def check_journal_trades():
    print("🔍 JOURNAL DATABASE INVESTIGATION")
    print("=" * 35)
    
    try:
        conn = sqlite3.connect('journal.db')
        cursor = conn.cursor()
        
        # Get recent journal entries
        cursor.execute('''
            SELECT id, symbol, direction, entry_price, status, created_at, metadata
            FROM journal_entries 
            WHERE created_at >= datetime('now', '-24 hours')
            ORDER BY created_at DESC
            LIMIT 10
        ''')
        
        entries = cursor.fetchall()
        
        if entries:
            print(f'📊 Found {len(entries)} recent journal entries:')
            print()
            
            for entry in entries:
                entry_id, symbol, direction, price, status, created_at, metadata = entry
                
                # Parse metadata if it exists
                meta_info = ''
                if metadata:
                    try:
                        meta = json.loads(metadata)
                        if 'order_id' in meta:
                            meta_info = f' | Order ID: {meta["order_id"]}'
                        if 'trade_id' in meta:
                            meta_info += f' | Trade ID: {meta["trade_id"]}'
                        if 'execution_price' in meta:
                            meta_info += f' | Exec: {meta["execution_price"]}'
                    except:
                        meta_info = f' | Meta: {metadata[:50]}...'
                
                print(f'{entry_id:2d}. {symbol} {direction} @ {price} | {status} | {created_at}{meta_info}')
        else:
            print('❌ No recent journal entries found')
        
        # Check for specific GBP and CAD trades today
        print('\n🎯 LOOKING FOR GBP_USD & USD_CAD TRADES TODAY:')
        print('-' * 42)
        
        cursor.execute('''
            SELECT id, symbol, direction, entry_price, status, created_at, metadata
            FROM journal_entries 
            WHERE (symbol LIKE '%GBP%' OR symbol LIKE '%CAD%') 
            AND created_at >= datetime('now', '-24 hours')
            ORDER BY created_at DESC
        ''')
        
        target_trades = cursor.fetchall()
        
        gbp_trades = []
        cad_trades = []
        
        if target_trades:
            for trade in target_trades:
                entry_id, symbol, direction, price, status, created_at, metadata = trade
                
                meta_info = ''
                if metadata:
                    try:
                        meta = json.loads(metadata)
                        if 'trade_id' in meta:
                            meta_info = f' (Trade ID: {meta["trade_id"]})'
                        if 'order_id' in meta:
                            meta_info += f' (Order ID: {meta["order_id"]})'
                    except:
                        pass
                
                trade_info = f'  ID {entry_id}: {symbol} {direction} @ {price} | {status} | {created_at}{meta_info}'
                
                if 'GBP' in symbol:
                    gbp_trades.append(trade_info)
                if 'CAD' in symbol:
                    cad_trades.append(trade_info)
                
                print(trade_info)
        
        # Summary
        print('\n📊 SUMMARY:')
        print('-' * 10)
        print(f'GBP_USD trades found: {len(gbp_trades)}')
        print(f'USD_CAD trades found: {len(cad_trades)}')
        
        if len(gbp_trades) > 0 and len(cad_trades) > 0:
            print('✅ Both trades recorded in journal')
        elif len(cad_trades) > 0 and len(gbp_trades) == 0:
            print('⚠️  Only USD_CAD recorded - GBP_USD may have failed after journal entry')
        else:
            print('❓ Unexpected result - check signal processing')
        
        # Check journal events for more details
        print('\n📋 RECENT JOURNAL EVENTS:')
        print('-' * 24)
        
        cursor.execute('''
            SELECT entry_id, event_type, details, created_at
            FROM journal_events 
            WHERE created_at >= datetime('now', '-24 hours')
            ORDER BY created_at DESC
            LIMIT 15
        ''')
        
        events = cursor.fetchall()
        
        if events:
            for event in events:
                entry_id, event_type, details, created_at = event
                print(f'  Entry {entry_id}: {event_type} | {details} | {created_at}')
        else:
            print('  No recent journal events found')
        
        conn.close()
        
    except Exception as e:
        print(f'❌ Error checking journal: {e}')
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_journal_trades()