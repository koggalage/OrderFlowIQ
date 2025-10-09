#!/usr/bin/env python3
"""
Check Gold (XAU/USD) margin requirements and account status
"""
import requests
import json
from smc_signals.config import get_settings

def check_gold_margin_issue():
    config = get_settings()
    headers = {
        'Authorization': f'Bearer {config.oanda_api_key}',
        'Content-Type': 'application/json'
    }
    
    print("=" * 60)
    print("🥇 GOLD (XAU/USD) MARGIN ANALYSIS")
    print("=" * 60)
    
    # Get account details
    print("\n💰 Account Details:")
    url = f'{config.oanda_base_url}/v3/accounts/{config.oanda_account_id}'
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        account = response.json()['account']
        balance = float(account.get('balance', 0))
        margin_used = float(account.get('marginUsed', 0))
        margin_available = float(account.get('marginAvailable', 0))
        open_trades = int(account.get('openTradeCount', 0))
        
        print(f"   Balance: ${balance:,.2f}")
        print(f"   Margin Used: ${margin_used:,.2f}")
        print(f"   Margin Available: ${margin_available:,.2f}")
        print(f"   Open Trades: {open_trades}")
    
    # Get current Gold price
    print(f"\n📊 Current Gold Price:")
    url = f'{config.oanda_base_url}/v3/accounts/{config.oanda_account_id}/pricing'
    params = {'instruments': 'XAU_USD'}
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        data = response.json()
        price_info = data['prices'][0]
        current_bid = float(price_info['bids'][0]['price'])
        current_ask = float(price_info['asks'][0]['price'])
        print(f"   Bid: ${current_bid:,.3f}")
        print(f"   Ask: ${current_ask:,.3f}")
        print(f"   Spread: ${current_ask - current_bid:.3f}")
        
        # Calculate margin requirement for 1 unit of Gold
        # OANDA typically requires 5% margin for Gold in practice accounts
        margin_rate = 0.05  # 5% margin requirement (typical for Gold)
        notional_value = current_ask * 1  # 1 unit of Gold
        required_margin = notional_value * margin_rate
        
        print(f"\n📈 Margin Calculation for 1 unit XAU/USD:")
        print(f"   Notional Value: ${notional_value:,.2f}")
        print(f"   Margin Rate: {margin_rate*100:.1f}%")
        print(f"   Required Margin: ${required_margin:,.2f}")
        
        if required_margin > margin_available:
            print(f"\n❌ INSUFFICIENT MARGIN!")
            print(f"   Required: ${required_margin:,.2f}")
            print(f"   Available: ${margin_available:,.2f}")
            print(f"   Shortfall: ${required_margin - margin_available:,.2f}")
            
            # Calculate max affordable units
            if margin_available > 0:
                max_units = margin_available / required_margin
                print(f"\n💡 Suggested Solutions:")
                print(f"   1. Reduce position size to {max_units:.3f} units")
                print(f"   2. Use fractional units (0.001, 0.01, 0.1)")
                print(f"   3. Close existing positions to free margin")
        else:
            print(f"\n✅ SUFFICIENT MARGIN AVAILABLE")
    
    # Check existing positions
    print(f"\n📋 Current Positions:")
    url = f'{config.oanda_base_url}/v3/accounts/{config.oanda_account_id}/positions'
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        positions = response.json()['positions']
        active_positions = []
        for pos in positions:
            long_units = float(pos['long']['units'])
            short_units = float(pos['short']['units'])
            if long_units != 0 or short_units != 0:
                active_positions.append(pos)
        
        if active_positions:
            print(f"   Active positions: {len(active_positions)}")
            for pos in active_positions:
                instrument = pos['instrument']
                long_units = float(pos['long']['units'])
                short_units = float(pos['short']['units'])
                net_units = long_units + short_units
                print(f"     {instrument}: Net={net_units:+.1f} (Long={long_units}, Short={short_units})")
        else:
            print("   No active positions")

if __name__ == "__main__":
    check_gold_margin_issue()