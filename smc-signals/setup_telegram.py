#!/usr/bin/env python3
"""
Telegram Setup Helper for SMC Signals
This script helps you configure and test Telegram notifications.
"""

import requests
import json
from pathlib import Path

def get_bot_info(bot_token):
    """Test bot token and get bot information."""
    try:
        url = f"https://api.telegram.org/bot{bot_token}/getMe"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                bot_info = data['result']
                return True, bot_info
            else:
                return False, f"API Error: {data.get('description', 'Unknown error')}"
        else:
            return False, f"HTTP Error: {response.status_code}"
    except Exception as e:
        return False, f"Connection Error: {str(e)}"

def get_chat_id(bot_token):
    """Get recent chats to find chat IDs."""
    try:
        url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                updates = data['result']
                chat_ids = []
                
                for update in updates[-10:]:  # Last 10 updates
                    if 'message' in update:
                        chat = update['message']['chat']
                        chat_id = chat['id']
                        chat_type = chat['type']
                        
                        if chat_type == 'private':
                            name = f"{chat.get('first_name', '')} {chat.get('last_name', '')}".strip()
                            chat_ids.append((chat_id, f"Private chat with {name}", chat_type))
                        elif chat_type in ['group', 'supergroup']:
                            title = chat.get('title', 'Unknown Group')
                            chat_ids.append((chat_id, f"Group: {title}", chat_type))
                        elif chat_type == 'channel':
                            title = chat.get('title', 'Unknown Channel')
                            username = chat.get('username', '')
                            if username:
                                chat_ids.append((f"@{username}", f"Channel: {title}", chat_type))
                            else:
                                chat_ids.append((chat_id, f"Channel: {title}", chat_type))
                
                return True, chat_ids
            else:
                return False, f"API Error: {data.get('description', 'Unknown error')}"
        else:
            return False, f"HTTP Error: {response.status_code}"
    except Exception as e:
        return False, f"Connection Error: {str(e)}"

def send_test_message(bot_token, chat_id):
    """Send a test message."""
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        
        message = """🤖 **SMC Signals Test Message**

✅ Telegram notifications are working!

Your SMC trading signals will be sent to this chat.

**What you'll receive:**
📈 New signal alerts
📊 Performance updates
⚠️ System notifications

Happy trading! 🚀"""

        data = {
            'chat_id': chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        
        response = requests.post(url, json=data, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('ok'):
                return True, "Test message sent successfully!"
            else:
                return False, f"API Error: {result.get('description', 'Unknown error')}"
        else:
            return False, f"HTTP Error: {response.status_code}"
    except Exception as e:
        return False, f"Connection Error: {str(e)}"

def main():
    """Main setup function."""
    print("🤖 SMC Signals - Telegram Setup Helper")
    print("=" * 50)
    
    # Get bot token
    print("\n📝 Step 1: Enter your Telegram Bot Token")
    print("(Get this from @BotFather on Telegram)")
    bot_token = input("Bot Token: ").strip()
    
    if not bot_token:
        print("❌ Bot token is required!")
        return
    
    # Test bot token
    print("\n🔍 Testing bot token...")
    success, result = get_bot_info(bot_token)
    
    if not success:
        print(f"❌ Bot token test failed: {result}")
        return
    
    bot_info = result
    print(f"✅ Bot token valid!")
    print(f"   Bot Name: {bot_info.get('first_name', 'Unknown')}")
    print(f"   Username: @{bot_info.get('username', 'Unknown')}")
    
    # Get chat options
    print("\n🔍 Finding available chats...")
    success, chat_data = get_chat_id(bot_token)
    
    if success and chat_data:
        print("\n📋 Available chats (send a message to your bot first to see private chats):")
        for i, (chat_id, description, chat_type) in enumerate(chat_data, 1):
            print(f"   {i}. {description} (ID: {chat_id})")
        
        # Let user choose
        print("\n📝 Choose a chat or enter custom recipient:")
        print("   - Enter a number to select from the list above")
        print("   - Enter @channelname for a public channel")
        print("   - Enter a chat ID number for private chats")
        
        choice = input("Your choice: ").strip()
        
        if choice.isdigit() and 1 <= int(choice) <= len(chat_data):
            selected_chat = chat_data[int(choice) - 1]
            recipient = selected_chat[0]
        else:
            recipient = choice
    else:
        print("\n📝 No recent chats found. Please:")
        print("   1. Send a message to your bot first, OR")
        print("   2. Enter your channel/chat manually")
        recipient = input("Enter @channelname or chat ID: ").strip()
    
    if not recipient:
        print("❌ Recipient is required!")
        return
    
    # Test sending message
    print(f"\n📤 Testing message sending to {recipient}...")
    success, result = send_test_message(bot_token, recipient)
    
    if success:
        print(f"✅ {result}")
        
        # Update .env file
        env_file = Path('.env')
        if env_file.exists():
            print("\n💾 Updating .env file...")
            
            with open(env_file, 'r') as f:
                content = f.read()
            
            # Update the configuration
            lines = content.split('\n')
            updated_lines = []
            
            for line in lines:
                if line.startswith('SMC_TELEGRAM_BOT_TOKEN='):
                    updated_lines.append(f'SMC_TELEGRAM_BOT_TOKEN={bot_token}')
                elif line.startswith('SMC_TELEGRAM_RECIPIENTS='):
                    updated_lines.append(f'SMC_TELEGRAM_RECIPIENTS={recipient}')
                elif line.startswith('SMC_TELEGRAM_ENABLED='):
                    updated_lines.append('SMC_TELEGRAM_ENABLED=true')
                else:
                    updated_lines.append(line)
            
            with open(env_file, 'w') as f:
                f.write('\n'.join(updated_lines))
            
            print("✅ .env file updated successfully!")
        
        print("\n🎉 Telegram notifications are now configured!")
        print("\n📋 Summary:")
        print(f"   Bot Token: {bot_token[:20]}...")
        print(f"   Recipient: {recipient}")
        print(f"   Status: Enabled")
        
        print("\n🚀 Next steps:")
        print("   1. Restart your SMC Signals system")
        print("   2. You'll receive notifications when new signals are generated")
        print("   3. Check the dashboard for real-time status")
        
    else:
        print(f"❌ Test message failed: {result}")
        print("\n💡 Common issues:")
        print("   - Make sure your bot is added to the channel as admin")
        print("   - For private chats, send /start to your bot first")
        print("   - Check that the chat ID or @username is correct")

if __name__ == "__main__":
    main()