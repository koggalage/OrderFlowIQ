#!/usr/bin/env python3
"""
Get Chat ID for the new Scalping Bot.
Bot Token: 8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0

INSTRUCTIONS:
1. Open Telegram
2. Search for the bot using token: 8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0
3. Start a conversation with /start
4. Send any message to the bot
5. Run this script to get your chat ID
"""

import requests
import time

def get_chat_id():
    """Get chat ID by monitoring bot updates."""
    bot_token = "8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0"
    
    print("🔍 SCALPING BOT CHAT ID FINDER")
    print("=" * 45)
    print(f"Bot Token: {bot_token[:15]}...")
    print()
    print("📋 INSTRUCTIONS:")
    print("1. Open Telegram app")
    print("2. Search for your bot using this token")
    print("3. Start conversation with /start")
    print("4. Send any message like 'hello'")
    print("5. Check output below for your chat ID")
    print()
    print("Monitoring for messages... (Press Ctrl+C to stop)")
    print("-" * 45)
    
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
                            print(f"✅ UPDATE .env WITH THIS CHAT ID: {chat_id}")
                            print(f"   Change SMC_TELEGRAM_RECIPIENTS={chat_id}")
                            print("-" * 45)
            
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

if __name__ == "__main__":
    get_chat_id()