#!/usr/bin/env python3
"""Check current Telegram configuration for scalp signals."""

import os
import sys
sys.path.append('.')

from smc_signals.config import get_settings

def check_telegram_config():
    """Check Telegram configuration."""
    print("🔍 TELEGRAM CONFIGURATION STATUS")
    print("=" * 50)
    
    config = get_settings()
    
    print(f"📱 Telegram Enabled: {config.telegram_enabled}")
    print(f"🤖 General Bot Token: {'✅ Set' if config.telegram_bot_token else '❌ Empty'}")
    print(f"👥 General Recipients: {'✅ Set' if config.telegram_recipients else '❌ Empty'}")
    print(f"🚀 SCALP Bot Token: {'✅ Set' if config.telegram_scalp_bot_token else '❌ Empty'}")
    print(f"📲 SCALP Recipients: {'✅ Set' if config.telegram_scalp_recipients else '❌ Empty'}")
    
    print(f"\n📋 ENVIRONMENT VARIABLES:")
    env_vars = [
        'SMC_TELEGRAM_BOT_TOKEN',
        'SMC_TELEGRAM_RECIPIENTS', 
        'SMC_TELEGRAM_SCALP_BOT_TOKEN',
        'SMC_TELEGRAM_SCALP_RECIPIENTS',
        'SMC_TELEGRAM_ENABLED'
    ]
    
    for var in env_vars:
        value = os.environ.get(var, '')
        status = '✅ Set' if value else '❌ Empty'
        print(f"  {var}: {status}")
    
    # Check if there's a working setup
    if config.telegram_scalp_bot_token and config.telegram_scalp_recipients:
        print(f"\n✅ SCALP Telegram is configured!")
    elif config.telegram_bot_token and config.telegram_recipients:
        print(f"\n⚠️ General Telegram configured, but no SCALP-specific setup")
    else:
        print(f"\n❌ No Telegram configuration found")
        print(f"💡 Set up tokens using: python telegram_setup_guide.py")

if __name__ == "__main__":
    check_telegram_config()