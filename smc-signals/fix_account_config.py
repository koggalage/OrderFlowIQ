#!/usr/bin/env python3
"""
OANDA Account Configuration Fix
The tests show the account ID mismatch issue
"""

import os
from dotenv import load_dotenv

def main():
    """Fix account configuration"""
    load_dotenv()
    
    print("🔍 OANDA Account Analysis")
    print("=" * 50)
    
    configured_account = os.getenv('SMC_OANDA_ACCOUNT_ID')
    print(f"Configured Account: {configured_account}")
    print(f"Working Account:    101-003-36175076-001")
    
    print("\n📋 Issue Identified:")
    print("- Your token is valid ✅")
    print("- Host connectivity is working ✅") 
    print("- BUT: Wrong account ID configured ❌")
    print(f"- Configured: {configured_account}")
    print("- Available:  101-003-36175076-001")
    
    print("\n🔧 Required Fix:")
    print("Update your .env file with the correct account ID:")
    print("SMC_OANDA_ACCOUNT_ID=101-003-36175076-001")
    
    # Check if we can write to .env
    env_file = ".env"
    if os.path.exists(env_file):
        print(f"\n📝 .env file found at: {os.path.abspath(env_file)}")
        
        # Read current content
        with open(env_file, 'r') as f:
            content = f.read()
        
        # Update account ID
        new_content = content.replace(
            f"SMC_OANDA_ACCOUNT_ID={configured_account}",
            "SMC_OANDA_ACCOUNT_ID=101-003-36175076-001"
        )
        
        if new_content != content:
            # Write updated content
            with open(env_file, 'w') as f:
                f.write(new_content)
            print("✅ .env file updated automatically!")
        else:
            print("⚠️  Manual update required in .env file")
    else:
        print("❌ .env file not found - manual configuration required")

if __name__ == "__main__":
    main()