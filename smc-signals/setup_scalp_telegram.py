#!/usr/bin/env python3
"""
Quick setup for Telegram notifications for scalp signals.
This will help configure your bot token and chat ID for immediate signal alerts.
"""

import os
import requests
from smc_signals.config import Settings

def get_bot_info(token):
    """Get bot information to verify token."""
    try:
        url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data['ok']:
                bot = data['result']
                print(f"✅ Bot verified: @{bot['username']} ({bot['first_name']})")
                return True
        print(f"❌ Bot token invalid: {response.text}")
        return False
    except Exception as e:
        print(f"❌ Error verifying bot: {e}")
        return False

def get_chat_id(token):
    """Get chat ID from recent messages."""
    try:
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data['ok'] and data['result']:
                for update in data['result'][-5:]:  # Last 5 messages
                    if 'message' in update:
                        chat = update['message']['chat']
                        chat_id = chat['id']
                        chat_type = chat['type']
                        name = chat.get('first_name', '') + ' ' + chat.get('last_name', '')
                        username = chat.get('username', 'No username')
                        print(f"📱 Chat ID: {chat_id} ({chat_type}) - {name.strip()} @{username}")
                return True
        print("❌ No recent messages found. Send a message to your bot first!")
        return False
    except Exception as e:
        print(f"❌ Error getting chat ID: {e}")
        return False

def send_test_message(token, chat_id):
    """Send a test message to verify setup."""
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        message = """🚀 SCALP Signal Bot Ready!

✅ Bot token configured
✅ Chat ID configured
✅ Real-time alerts enabled

You will now receive instant notifications when FVG taps and other scalp signals are detected!

📊 Monitoring: EUR/USD, GBP/USD, USD/JPY, USD/CHF, AUD/USD, USD/CAD, NZD/USD
⏱️ Frequency: Every 30 seconds
📡 Data Source: OANDA (Real-time)"""

        data = {
            'chat_id': chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        
        response = requests.post(url, json=data, timeout=10)
        if response.status_code == 200:
            print("✅ Test message sent successfully!")
            return True
        else:
            print(f"❌ Failed to send message: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error sending test message: {e}")
        return False

def main():
    print("🤖 SCALP Telegram Bot Setup")
    print("=" * 40)
    
    # Get bot token
    bot_token = input("Enter your Telegram bot token (from @BotFather): ").strip()
    if not bot_token:
        print("❌ Bot token required!")
        return
    
    # Verify bot
    if not get_bot_info(bot_token):
        return
    
    print("\n📱 Getting Chat IDs...")
    print("💡 Send a message to your bot first, then press Enter")
    input("Press Enter when you've sent a message to your bot...")
    
    # Get chat IDs
    if not get_chat_id(bot_token):
        return
    
    # Get chat ID from user
    chat_id = input("\nEnter the chat ID you want to use: ").strip()
    if not chat_id:
        print("❌ Chat ID required!")
        return
    
    # Test message
    print("\n📤 Sending test message...")
    if not send_test_message(bot_token, chat_id):
        return
    
    # Create .env file
    env_content = f"""# SCALP Signal Telegram Configuration
TELEGRAM_SCALP_BOT_TOKEN={bot_token}
TELEGRAM_SCALP_RECIPIENTS={chat_id}
TELEGRAM_ENABLED=true
TELEGRAM_TIMEOUT=10

# OANDA Configuration
OANDA_TOKEN=42338e205b7311b731858e8e2ae46d37-2cda8d44a26b182685779cdd55e430d8
OANDA_ACCOUNT_ID=101-004-28238843-001
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print(f"\n✅ Configuration saved to .env")
    print("\n🚀 Setup complete! Your scalp bot is ready to send real-time signals.")
    print("\n💡 To start receiving signals, run:")
    print("   python scalp_scheduler.py")

if __name__ == "__main__":
    main()