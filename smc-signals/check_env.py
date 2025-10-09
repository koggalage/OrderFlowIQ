#!/usr/bin/env python3
"""Check Environment Variables"""

import os
from dotenv import load_dotenv

load_dotenv()

print("Environment Check:")
print("==================")
print(f"SMC_OANDA_ACCOUNT_ID: {os.getenv('SMC_OANDA_ACCOUNT_ID')}")
api_key = os.getenv('SMC_OANDA_API_KEY')
if api_key:
    print(f"SMC_OANDA_API_KEY: ***{api_key[-8:]}")
else:
    print("SMC_OANDA_API_KEY: NOT SET")
print(f"SMC_OANDA_BASE_URL: {os.getenv('SMC_OANDA_BASE_URL')}")