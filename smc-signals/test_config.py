#!/usr/bin/env python3
"""
Test configuration loading and verify all components
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_config():
    print("🔧 Testing Configuration Loading...")
    print("=" * 50)
    
    # Test environment loading
    try:
        from dotenv import load_dotenv
        env_path = project_root / '.env'
        if env_path.exists():
            load_dotenv(env_path)
            print(f"✅ Loaded .env from: {env_path}")
        else:
            print(f"❌ .env file not found at: {env_path}")
    except ImportError:
        print("❌ python-dotenv not installed")
    
    print("\n📊 Environment Variables:")
    print("-" * 30)
    
    # Test OANDA configuration
    oanda_key = os.getenv('SMC_OANDA_API_KEY')
    oanda_account = os.getenv('SMC_OANDA_ACCOUNT_ID')
    auto_trading = os.getenv('SMC_AUTO_TRADING_ENABLED', 'false').lower() == 'true'
    
    print(f"OANDA API Key: {'✅ SET' if oanda_key else '❌ MISSING'}")
    print(f"OANDA Account: {'✅ SET' if oanda_account else '❌ MISSING'}")
    print(f"Auto Trading: {'✅ ENABLED' if auto_trading else '⚪ DISABLED'}")
    
    # Test Telegram configuration
    scalp_bot = os.getenv('SMC_TELEGRAM_SCALP_BOT_TOKEN')
    scalp_chat = os.getenv('SMC_TELEGRAM_SCALP_RECIPIENTS')
    trading_bot = os.getenv('SMC_TRADING_BOT_TOKEN')
    trading_chat = os.getenv('SMC_TRADING_CHAT_ID')
    
    print(f"SCALP Bot Token: {'✅ SET' if scalp_bot else '❌ MISSING'}")
    print(f"SCALP Chat ID: {'✅ SET' if scalp_chat else '❌ MISSING'}")
    print(f"Trading Bot Token: {'✅ SET' if trading_bot else '❌ MISSING'}")
    print(f"Trading Chat ID: {'✅ SET' if trading_chat else '❌ MISSING'}")
    
    print("\n🧪 Testing Components:")
    print("-" * 30)
    
    # Test OANDA client
    try:
        from smc_signals.trading.oanda_client import OandaClient
        client = OandaClient()
        print("✅ OANDA Client initialized")
        
        # Test connection
        try:
            account_info = client.get_account_info()
            print("✅ OANDA Connection successful")
            print(f"   Account Balance: {account_info.get('balance', 'N/A')}")
        except Exception as e:
            print(f"❌ OANDA Connection failed: {e}")
            
    except Exception as e:
        print(f"❌ OANDA Client failed: {e}")
    
    # Test Telegram
    try:
        from smc_signals.notifications.telegram_notifier import TelegramNotifier
        notifier = TelegramNotifier(signal_type='SCALP')
        print("✅ Telegram Notifier initialized")
        
        # Test sending
        try:
            test_msg = "🧪 Test message from OrderFlowIQ"
            # Don't actually send, just validate config
            if scalp_bot and scalp_chat:
                print("✅ Telegram configuration valid for SCALP signals")
            else:
                print("❌ Telegram configuration incomplete for SCALP signals")
        except Exception as e:
            print(f"❌ Telegram test failed: {e}")
            
    except Exception as e:
        print(f"❌ Telegram Notifier failed: {e}")
    
    print("\n📋 Recommendations:")
    print("-" * 30)
    
    if not (oanda_key and oanda_account):
        print("• Configure OANDA API credentials for live trading")
    if not auto_trading:
        print("• Set SMC_AUTO_TRADING_ENABLED=true to enable order placement")
    if not (scalp_bot and scalp_chat):
        print("• Configure SCALP Telegram bot for signal notifications")
    if not (trading_bot and trading_chat):
        print("• Configure Trading Telegram bot for order notifications")
    
    print("\n🚀 Ready to restart services with proper configuration!")

if __name__ == "__main__":
    test_config()