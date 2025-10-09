#!/usr/bin/env python3
"""
Simple OANDA Position Check
"""

import requests
import json
from smc_signals.config import get_settings

def check_positions_simple():
    print("🔍 CHECKING OANDA POSITIONS")
    print("=" * 30)
    
    config = get_settings()
    
    # Get API details from config
    api_key = getattr(config, 'oanda_api_key', None)
    account_id = getattr(config, 'oanda_account_id', None)
    environment = getattr(config, 'oanda_environment', 'practice')
    
    if not api_key or not account_id:
        print("❌ OANDA API credentials not found in config")
        return
    
    # Set base URL
    if environment == 'live':
        base_url = "https://api-fxtrade.oanda.com/v3"
    else:
        base_url = "https://api-fxpractice.oanda.com/v3"
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    try:
        # Get open positions
        print(f"🌐 Checking {environment} account: {account_id}")
        
        url = f"{base_url}/accounts/{account_id}/openPositions"
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            positions = data.get('positions', [])
            
            if positions:
                print(f"✅ Found {len(positions)} open positions:")
                for i, pos in enumerate(positions, 1):
                    instrument = pos.get('instrument', 'Unknown')
                    long_units = pos.get('long', {}).get('units', '0')
                    short_units = pos.get('short', {}).get('units', '0')
                    
                    if long_units != '0':
                        print(f"  {i}. {instrument}: LONG {long_units} units")
                    if short_units != '0':
                        print(f"  {i}. {instrument}: SHORT {abs(int(short_units))} units")
            else:
                print("❌ No open positions found")
                
        else:
            print(f"❌ Error getting positions: {response.status_code}")
            print(f"Response: {response.text}")
            
        # Also get recent transactions
        print(f"\n📋 RECENT TRANSACTIONS (Last 5):")
        print("-" * 32)
        
        trans_url = f"{base_url}/accounts/{account_id}/transactions"
        trans_response = requests.get(trans_url, headers=headers, params={'count': 10})
        
        if trans_response.status_code == 200:
            trans_data = trans_response.json()
            transactions = trans_data.get('transactions', [])
            
            # Filter for today's order and trade transactions
            today_transactions = []
            for txn in transactions:
                if txn.get('time', '').startswith('2025-10-08') and \
                   ('ORDER' in txn.get('type', '') or 'TRADE' in txn.get('type', '')):
                    today_transactions.append(txn)
            
            if today_transactions:
                for i, txn in enumerate(reversed(today_transactions[-5:]), 1):
                    txn_type = txn.get('type', 'Unknown')
                    instrument = txn.get('instrument', 'Unknown')
                    units = txn.get('units', 'Unknown')
                    time = txn.get('time', 'Unknown')
                    
                    print(f"  {i}. {time} | {txn_type} | {instrument} | {units} units")
            else:
                print("  No recent order/trade transactions found")
                
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_positions_simple()