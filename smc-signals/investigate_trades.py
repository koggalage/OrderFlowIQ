#!/usr/bin/env python3
"""
Check OANDA Account Status and Recent Trades
"""

from smc_signals.config import get_settings
from smc_signals.trading.oanda_trading import OandaTradingClient
import json
from datetime import datetime, timedelta

def check_oanda_account():
    print("🔍 OANDA ACCOUNT INVESTIGATION")
    print("=" * 40)
    
    config = get_settings()
    client = OandaTradingClient(config)
    
    try:
        # 1. Check open positions
        print("\n📊 CURRENT OPEN POSITIONS:")
        print("-" * 25)
        
        positions = client.get_open_positions()
        if positions:
            print(f"Found {len(positions)} open positions:")
            for i, pos in enumerate(positions, 1):
                print(f"  {i}. {pos}")
        else:
            print("❌ No open positions found")
        
        # 2. Get recent transactions
        print("\n📋 RECENT TRANSACTIONS (Last 10):")
        print("-" * 35)
        
        transactions = client.get_recent_transactions(count=10)
        if transactions:
            print(f"Found {len(transactions)} recent transactions:")
            
            # Look for today's trades specifically
            today_trades = []
            
            for i, txn in enumerate(reversed(transactions), 1):  # Most recent first
                txn_time = txn.get('time', 'Unknown')
                txn_type = txn.get('type', 'Unknown')
                instrument = txn.get('instrument', 'Unknown')
                units = txn.get('units', 'Unknown')
                reason = txn.get('reason', 'Unknown')
                
                print(f"  {i:2d}. {txn_time} | {txn_type} | {instrument} | {units} units | {reason}")
                
                # Check if this is from today and is a trade-related transaction
                if 'ORDER' in txn_type or 'TRADE' in txn_type:
                    today_trades.append(txn)
        else:
            print("❌ No recent transactions found")
        
        # 3. Check account summary
        print("\n💰 ACCOUNT SUMMARY:")
        print("-" * 18)
        
        summary = client.get_account_summary()
        if summary:
            balance = summary.get('balance', 'N/A')
            unrealized_pl = summary.get('unrealizedPL', 'N/A')
            margin_used = summary.get('marginUsed', 'N/A')
            open_trades = summary.get('openTradeCount', 'N/A')
            
            print(f"  Balance: {balance}")
            print(f"  Unrealized P&L: {unrealized_pl}")
            print(f"  Margin Used: {margin_used}")
            print(f"  Open Trades: {open_trades}")
        else:
            print("❌ Could not get account summary")
        
        # 4. Look for GBP_USD and USD_CAD specifically
        print("\n🔍 SEARCHING FOR GBP_USD & USD_CAD TRADES:")
        print("-" * 42)
        
        gbp_found = False
        usd_cad_found = False
        
        if transactions:
            for txn in transactions:
                instrument = txn.get('instrument', '')
                txn_type = txn.get('type', '')
                
                if 'GBP_USD' in instrument and ('ORDER' in txn_type or 'TRADE' in txn_type):
                    gbp_found = True
                    print(f"  ✅ GBP_USD transaction: {txn_type} - {txn.get('time', 'N/A')}")
                    print(f"     Units: {txn.get('units', 'N/A')}, Price: {txn.get('price', 'N/A')}")
                
                if 'USD_CAD' in instrument and ('ORDER' in txn_type or 'TRADE' in txn_type):
                    usd_cad_found = True
                    print(f"  ✅ USD_CAD transaction: {txn_type} - {txn.get('time', 'N/A')}")
                    print(f"     Units: {txn.get('units', 'N/A')}, Price: {txn.get('price', 'N/A')}")
        
        if not gbp_found:
            print("  ❌ No GBP_USD transactions found")
        if not usd_cad_found:
            print("  ❌ No USD_CAD transactions found")
        
        # 5. Analysis
        print("\n🔍 ANALYSIS:")
        print("-" * 12)
        
        if gbp_found and usd_cad_found:
            print("  ✅ Both trades appear in transaction history")
            if not positions or len([p for p in positions if 'GBP_USD' in str(p)]) == 0:
                print("  ⚠️  GBP_USD trade may have been closed or rejected")
        elif usd_cad_found and not gbp_found:
            print("  ⚠️  Only USD_CAD trade found - GBP_USD may have failed")
        else:
            print("  ❌ Investigation needed - check logs for errors")
        
    except Exception as e:
        print(f"❌ Error investigating account: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_oanda_account()