#!/usr/bin/env python3
"""Debug Configuration Values"""

from dotenv import load_dotenv
from smc_signals.config import get_settings

load_dotenv()

print("Configuration Debug:")
print("===================")

config = get_settings()
print(f"config.oanda_account_id: '{config.oanda_account_id}'")
print(f"config.oanda_api_key: {'***' + config.oanda_api_key[-8:] if config.oanda_api_key else 'NOT SET'}")  
print(f"config.oanda_base_url: '{config.oanda_base_url}'")

# Test direct initialization
try:
    from smc_signals.trading.oanda_trading import OandaTradingClient
    
    print("\nTesting OandaTradingClient initialization:")
    client = OandaTradingClient(
        account_id=config.oanda_account_id,
        api_key=config.oanda_api_key,
        base_url=config.oanda_base_url
    )
    print("✅ Client initialized successfully")
    print(f"  Account ID: {client.account_id}")
    print(f"  Base URL: {client.base_url}")
    
    # Test account details
    print("\nTesting account details:")
    account_details = client.get_account_details()
    if account_details:
        print(f"✅ Account details retrieved")
        print(f"  Balance: ${account_details.get('balance', 'N/A')}")
        print(f"  Available: ${account_details.get('available_balance', 'N/A')}")
    else:
        print("❌ Failed to get account details")
        
except Exception as e:
    print(f"❌ Client initialization failed: {e}")
    import traceback
    traceback.print_exc()