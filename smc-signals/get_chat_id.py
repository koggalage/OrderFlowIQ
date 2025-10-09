#!/usr/bin/env python3
"""
Script to help get the correct Telegram Chat ID for the OFIQ Signal Bot.
Run this script and then send a message to your bot or group to get the chat ID.
"""

import requests
import time
from smc_signals.config import Settings

def get_chat_id():
    """Get chat ID by monitoring bot updates."""
    try:
        config = Settings()
        bot_token = config.telegram_bot_token
        
        if not bot_token:
            print("❌ Bot token not configured!")
            return
        
        print("🔍 TELEGRAM CHAT ID FINDER")
        print("=" * 35)
        print(f"Bot: @OFIQ_signal_bot")
        print(f"Token: {bot_token[:10]}...")
        print()
        print("📋 INSTRUCTIONS:")
        print("1. Open Telegram")
        print("2. Search for @OFIQ_signal_bot")
        print("3. Send a message to the bot (like 'hello')")
        print("4. OR add the bot to your group and send a message")
        print("5. Check the output below for your chat ID")
        print()
        print("Monitoring for messages... (Press Ctrl+C to stop)")
        print("-" * 50)
        
        offset = 0
        while True:
            try:
                # Get updates from Telegram
                url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
                params = {"offset": offset, "timeout": 10}
                
                response = requests.get(url, params=params, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get('ok') and data.get('result'):
                        for update in data['result']:
                            offset = update['update_id'] + 1
                            
                            if 'message' in update:
                                message = update['message']
                                chat = message['chat']
                                
                                chat_id = chat['id']
                                chat_type = chat['type']
                                chat_title = chat.get('title', 'Private Chat')
                                user_name = message['from'].get('first_name', 'Unknown')
                                
                                print(f"💬 New message received!")
                                print(f"   Chat ID: {chat_id}")
                                print(f"   Chat Type: {chat_type}")
                                print(f"   Chat Title: {chat_title}")
                                print(f"   From: {user_name}")
                                print(f"   Message: {message.get('text', 'N/A')}")
                                print()
                                print(f"✅ Use this Chat ID in your config: {chat_id}")
                                print("-" * 50)
                
                else:
                    print(f"❌ HTTP Error: {response.status_code}")
                    time.sleep(5)
                    
            except requests.exceptions.Timeout:
                print("⏱️  Waiting for messages...")
                continue
            except KeyboardInterrupt:
                print("\n🛑 Stopping chat ID finder...")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                time.sleep(5)
                
    except Exception as e:
        print(f"❌ Setup error: {e}")

if __name__ == "__main__":
    get_chat_id()