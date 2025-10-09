#!/usr/bin/env python3
"""Check what symbols are being analyzed for signal detection"""

import sqlite3
import os

def check_analyzed_symbols():
    print("🔍 CHECKING SYMBOLS FOR SIGNAL DETECTION")
    print("=" * 50)
    
    # Check signals database
    signals_db = 'signals.db'
    if os.path.exists(signals_db):
        print(f"\n📊 SIGNALS DATABASE ({signals_db}):")
        conn = sqlite3.connect(signals_db)
        cursor = conn.cursor()
        
        # Get distinct symbols from signals
        cursor.execute("SELECT DISTINCT symbol FROM signals ORDER BY symbol")
        symbols = cursor.fetchall()
        
        print(f"📈 Current symbols being analyzed ({len(symbols)} total):")
        for symbol in symbols:
            print(f"  ✓ {symbol[0]}")
        
        # Get symbol counts
        cursor.execute("SELECT symbol, COUNT(*) as signal_count FROM signals GROUP BY symbol ORDER BY signal_count DESC")
        symbol_counts = cursor.fetchall()
        
        print(f"\n📈 Signal generation by symbol:")
        for symbol, count in symbol_counts:
            print(f"  {symbol}: {count} signals")
        
        conn.close()
    else:
        print("❌ signals.db not found")
    
    # Check journal database for traded symbols
    journal_db = 'journal.db'
    if os.path.exists(journal_db):
        print(f"\n💰 JOURNAL DATABASE ({journal_db}):")
        conn = sqlite3.connect(journal_db)
        cursor = conn.cursor()
        
        cursor.execute("SELECT DISTINCT symbol FROM journal_entries ORDER BY symbol")
        traded_symbols = cursor.fetchall()
        
        print(f"💱 Symbols with trades ({len(traded_symbols)} total):")
        for symbol in traded_symbols:
            print(f"  ✓ {symbol[0]}")
        
        conn.close()
    else:
        print("❌ journal.db not found")
    
    # Check configuration files for symbol lists
    print(f"\n⚙️ CHECKING CONFIGURATION:")
    
    # Check data directory for available data files
    data_dir = '../data'
    if os.path.exists(data_dir):
        print(f"\n📁 DATA FILES AVAILABLE:")
        data_files = [f for f in os.listdir(data_dir) if f.endswith('.parquet')]
        symbols_from_files = set()
        
        for file in sorted(data_files):
            # Extract symbol from filename (e.g., EURUSD_X_15m.parquet -> EURUSD_X)
            parts = file.replace('.parquet', '').split('_')
            if len(parts) >= 2:
                symbol = '_'.join(parts[:-1])  # Everything except the timeframe
                symbols_from_files.add(symbol)
                print(f"  📊 {file}")
        
        print(f"\n🎯 UNIQUE SYMBOLS FROM DATA FILES ({len(symbols_from_files)} total):")
        for symbol in sorted(symbols_from_files):
            print(f"  ✓ {symbol}")
    
    # Check the OANDA symbol mapping
    print(f"\n🔗 OANDA SYMBOL MAPPING:")
    try:
        import sys
        sys.path.append('.')
        from smc_signals.trading.oanda_trading import OandaTradingClient
        
        client = OandaTradingClient()
        symbol_map = client.symbol_map
        
        print(f"📋 Supported symbols ({len(symbol_map)} total):")
        for yahoo_symbol, oanda_symbol in sorted(symbol_map.items()):
            print(f"  {yahoo_symbol} → {oanda_symbol}")
            
    except Exception as e:
        print(f"⚠️ Could not load OANDA symbol mapping: {e}")

if __name__ == "__main__":
    check_analyzed_symbols()