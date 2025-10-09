#!/usr/bin/env python3
"""
Verify Order Notification Configuration
Confirms the bot ID and chat group ID are correctly configured
"""

import os
from dotenv import load_dotenv

def verify_config():
    """Verify the trading bot configuration"""
    
    load_dotenv()
    
    print("🔍 Order Notification Configuration")
    print("=" * 50)
    
    # Expected values
    expected_bot = "7735235027:AAFR37mad85IumgfM7PTxdoSC63GmN8gKO4"
    expected_chat = "-4973697287"
    
    # Actual values
    actual_bot = os.getenv('SMC_TRADING_BOT_TOKEN')
    actual_chat = os.getenv('SMC_TRADING_CHAT_ID')
    
    print(f"Expected Bot ID: {expected_bot}")
    print(f"Actual Bot ID:   {actual_bot}")
    print(f"Bot Match: {'✅ YES' if actual_bot == expected_bot else '❌ NO'}")
    
    print(f"\nExpected Chat ID: {expected_chat}")
    print(f"Actual Chat ID:   {actual_chat}")
    print(f"Chat Match: {'✅ YES' if actual_chat == expected_chat else '❌ NO'}")
    
    if actual_bot == expected_bot and actual_chat == expected_chat:
        print("\n🎉 Configuration is CORRECT!")
        print("\n📋 Notification Details:")
        print(f"   🤖 Bot ID: {expected_bot}")
        print(f"   💬 Chat Group: {expected_chat}")
        print("\n📨 Messages will be sent to:")
        print("   • Order placements")
        print("   • Order closures (WIN/LOSS status)")
        print("   • Order failures")
        
        return True
    else:
        print("\n❌ Configuration MISMATCH!")
        return False

if __name__ == "__main__":
    verify_config()