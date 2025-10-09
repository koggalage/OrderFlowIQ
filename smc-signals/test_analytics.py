#!/usr/bin/env python3
"""Test analytics data retrieval"""

import sqlite3
import pandas as pd

def test_analytics():
    try:
        # Test signals database
        print("=== TESTING SIGNALS DATABASE ===")
        signals_conn = sqlite3.connect('signals.db')
        
        # Simple signals query
        signals_df = pd.read_sql_query("""
            SELECT signal_id, symbol, direction, confidence, created_at, 
                   signal_type, outcome
            FROM signals 
            ORDER BY created_at DESC
            LIMIT 5
        """, signals_conn)
        signals_conn.close()
        
        print(f"Signals found: {len(signals_df)}")
        if not signals_df.empty:
            print(signals_df[['signal_id', 'symbol', 'confidence', 'signal_type']].head())
        
        # Test journal database
        print("\n=== TESTING JOURNAL DATABASE ===")
        journal_conn = sqlite3.connect('journal.db')
        
        # Simple journal query
        trades_df = pd.read_sql_query("""
            SELECT trade_id, signal_id, symbol, side, status, 
                   entry_time, realized_pnl_usd
            FROM journal_entries 
            ORDER BY entry_time DESC
            LIMIT 5
        """, journal_conn)
        journal_conn.close()
        
        print(f"Trades found: {len(trades_df)}")
        if not trades_df.empty:
            print(trades_df[['trade_id', 'symbol', 'status', 'realized_pnl_usd']].head())
        
        # Calculate basic stats
        print("\n=== BASIC STATISTICS ===")
        print(f"Total signals: {len(signals_df)}")
        print(f"Total trades: {len(trades_df)}")
        
        if not trades_df.empty:
            open_trades = len(trades_df[trades_df['status'] == 'OPEN'])
            print(f"Open trades: {open_trades}")
            
            # Check for completed trades
            completed_trades = trades_df[trades_df['realized_pnl_usd'].notna()]
            print(f"Completed trades: {len(completed_trades)}")
            
            if not completed_trades.empty:
                total_pnl = completed_trades['realized_pnl_usd'].sum()
                print(f"Total P&L: ${total_pnl:.2f}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_analytics()