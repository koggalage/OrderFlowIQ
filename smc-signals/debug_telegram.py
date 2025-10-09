#!/usr/bin/env python3
"""
Debug Telegram notification delivery issues
"""

import sys
from pathlib import Path
import requests

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

from smc_signals.config import Settings
from smc_signals.notifications.telegram import TelegramNotifier

def test_bot_connection():
    """Test basic bot connectivity"""
    print("🔧 TESTING BOT CONNECTION...")
    try:
        config = Settings()
        
        if not config.telegram_bot_token:
            print("❌ No bot token configured")
            return False
            
        url = f'https://api.telegram.org/bot{config.telegram_bot_token}/getMe'
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            bot_info = response.json()
            if bot_info.get('ok'):
                result = bot_info['result']
                print("✅ Bot connection: SUCCESS")
                print(f"   Bot name: {result['first_name']}")
                print(f"   Bot username: @{result['username']}")
                return True
            else:
                print("❌ Bot authentication failed")
                print(f"   Error: {bot_info.get('description', 'Unknown')}")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

def test_chat_access():
    """Test if bot can access the configured chat"""
    print("\n💬 TESTING CHAT ACCESS...")
    try:
        config = Settings()
        
        if not config.telegram_recipients:
            print("❌ No recipients configured")
            return False
            
        # Get first recipient
        recipients = config.telegram_recipients.split(',')
        chat_id = recipients[0].strip()
        print(f"   Testing chat ID: {chat_id}")
        
        # Try to get chat info
        url = f'https://api.telegram.org/bot{config.telegram_bot_token}/getChat'
        params = {'chat_id': chat_id}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            chat_info = response.json()
            if chat_info.get('ok'):
                result = chat_info['result']
                print("✅ Chat access: SUCCESS")
                print(f"   Chat type: {result.get('type', 'unknown')}")
                if 'title' in result:
                    print(f"   Chat title: {result['title']}")
                return True
            else:
                print("❌ Chat access failed")
                print(f"   Error: {chat_info.get('description', 'Unknown')}")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Chat access test failed: {e}")
        return False

def send_test_message():
    """Send a test message"""
    print("\n📤 SENDING TEST MESSAGE...")
    try:
        config = Settings()
        
        if not config.telegram_recipients:
            print("❌ No recipients configured")
            return False
            
        recipients = config.telegram_recipients.split(',')
        chat_id = recipients[0].strip()
        
        # Send test message
        url = f'https://api.telegram.org/bot{config.telegram_bot_token}/sendMessage'
        
        test_message = """🧪 <b>Test Message</b>

This is a test message from your SMC Signals bot.

⏰ Time: <code>2025-10-01 03:30 SGT</code>
🤖 Bot: <code>@OFIQ_signal_bot</code>

If you receive this message, your Telegram notifications are working correctly!"""
        
        data = {
            'chat_id': chat_id,
            'text': test_message,
            'parse_mode': 'HTML'
        }
        
        response = requests.post(url, data=data, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('ok'):
                print("✅ Test message sent successfully!")
                print(f"   Message ID: {result['result']['message_id']}")
                print(f"   Sent to chat: {chat_id}")
                return True
            else:
                print("❌ Message send failed")
                print(f"   Error: {result.get('description', 'Unknown')}")
                error_code = result.get('error_code')
                if error_code == 403:
                    print("   💡 Bot was blocked or chat not found")
                    print("   💡 Make sure you've started the bot with /start")
                elif error_code == 400:
                    print("   💡 Invalid chat ID or message format")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Test message failed: {e}")
        return False

def check_bot_permissions():
    """Check bot permissions in the chat"""
    print("\n🔐 CHECKING BOT PERMISSIONS...")
    try:
        config = Settings()
        
        recipients = config.telegram_recipients.split(',')
        chat_id = recipients[0].strip()
        
        # Get bot info in chat
        url = f'https://api.telegram.org/bot{config.telegram_bot_token}/getChatMember'
        params = {
            'chat_id': chat_id,
            'user_id': '7438692781'  # Bot ID from previous tests
        }
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('ok'):
                member = result['result']
                status = member.get('status', 'unknown')
                print(f"✅ Bot status in chat: {status}")
                
                if status in ['administrator', 'creator']:
                    print("   ✅ Bot has admin privileges")
                elif status == 'member':
                    print("   ✅ Bot is a member")
                elif status == 'kicked':
                    print("   ❌ Bot was kicked from chat")
                elif status == 'left':
                    print("   ❌ Bot left the chat")
                else:
                    print(f"   ⚠️  Unknown status: {status}")
                    
                return status in ['administrator', 'creator', 'member']
            else:
                print("❌ Permission check failed")
                print(f"   Error: {result.get('description', 'Unknown')}")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Permission check failed: {e}")
        return False

def show_config_info():
    """Show current configuration"""
    print("\n⚙️  CURRENT CONFIGURATION:")
    try:
        config = Settings()
        print(f"   Telegram enabled: {config.telegram_enabled}")
        print(f"   Bot token: {'✅ Set' if config.telegram_bot_token else '❌ Missing'}")
        print(f"   Recipients: {config.telegram_recipients if config.telegram_recipients else '❌ Not set'}")
        print(f"   Timeout: {config.telegram_timeout}s")
    except Exception as e:
        print(f"❌ Config error: {e}")

def main():
    """Run all diagnostic tests"""
    print("=" * 60)
    print("🔔 TELEGRAM NOTIFICATION TROUBLESHOOTING")
    print("=" * 60)
    
    show_config_info()
    
    # Run tests in order
    tests = [
        test_bot_connection,
        test_chat_access,
        check_bot_permissions,
        send_test_message
    ]
    
    results = []
    for test in tests:
        results.append(test())
        if not results[-1]:
            print(f"\n❌ Test failed, stopping here...")
            break
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 DIAGNOSTIC SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! You should receive notifications.")
        print("If you still don't receive them, check:")
        print("   1. Your phone's notification settings")
        print("   2. Telegram app is running")
        print("   3. Check spam/muted chats")
    else:
        print("⚠️  Issues found. Common solutions:")
        print("   1. Start your bot with /start command")
        print("   2. Check if bot was blocked")
        print("   3. Verify chat ID is correct")
        print("   4. Ensure bot has message permissions")

if __name__ == "__main__":
    main()