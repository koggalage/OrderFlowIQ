#!/usr/bin/env python3
"""
Check recent OANDA transactions
"""

import os
import sys
import requests
import json

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(__file__))

def check_recent_transactions():
    """Check recent OANDA transactions."""
    try:
        from smc_signals.trading.oanda_trading import OandaTradingClient
        from smc_signals.config import get_settings
        
        config = get_settings()
        client = OandaTradingClient(
            account_id=config.oanda_account_id,
            api_key=config.oanda_api_key,
            base_url=config.oanda_base_url
        )
        
        print("🔍 CHECKING RECENT OANDA TRANSACTIONS")
        print("=" * 50)
        
        # Get recent transactions
        url = f"{client.base_url}/v3/accounts/{client.account_id}/transactions/idrange"
        params = {'from': '75', 'to': '90'}
        
        response = requests.get(url, headers=client.headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            transactions = data.get('transactions', [])
            
            print(f"📊 Found {len(transactions)} recent transactions:")
            
            for t in transactions:
                tx_id = t.get('id', 'N/A')
                tx_type = t.get('type', 'N/A')
                instrument = t.get('instrument', 'N/A')
                reason = t.get('reason', 'N/A')
                time = t.get('time', 'N/A')
                
                if tx_type in ['MARKET_ORDER', 'ORDER_FILL', 'TAKE_PROFIT', 'STOP_LOSS']:
                    units = t.get('units', t.get('requestedUnits', 'N/A'))
                    price = t.get('price', 'N/A')
                    
                    print(f"   {tx_id}: {tx_type}")
                    print(f"      Instrument: {instrument}")
                    print(f"      Units: {units}")
                    print(f"      Price: {price}")
                    print(f"      Time: {time}")
                    print(f"      Reason: {reason}")
                    print()
        else:
            print(f"❌ Failed to get transactions: {response.status_code}")
            print(f"Response: {response.text}")
        
        # Also check current open trades
        print(f"🔍 CURRENT OPEN TRADES:")
        trades = client.get_open_trades()
        
        if trades:
            for i, trade in enumerate(trades, 1):
                print(f"   Trade {i}:")
                print(f"      ID: {trade.get('id')}")
                print(f"      Instrument: {trade.get('instrument')}")
                print(f"      Units: {trade.get('currentUnits')}")
                print(f"      Open Price: {trade.get('price')}")
                print(f"      Unrealized P&L: {trade.get('unrealizedPL')}")
                print()
        else:
            print("   No open trades")
        
    except Exception as e:
        print(f"❌ Error checking transactions: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_recent_transactions()