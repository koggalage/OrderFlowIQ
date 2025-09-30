#!/usr/bin/env python3
"""Get bot information for Telegram setup."""

import requests

def get_bot_info():
    token = '7370740894:AAGevJ7eJJZpb2RiBLhpGqoI7D2c-9D0EGs'
    url = f'https://api.telegram.org/bot{token}/getMe'
    
    try:
        response = requests.get(url)
        print(f'Response status: {response.status_code}')
        print(f'Response: {response.text}')
        
        if response.status_code == 200:
            bot_info = response.json()['result']
            print('✅ Bot Information:')
            print(f'   Name: {bot_info["first_name"]}')
            print(f'   Username: @{bot_info["username"]}')
            print('')
            print('🔧 To enable notifications:')
            print(f'   1. Open Telegram and search for: @{bot_info["username"]}')
            print('   2. Send /start to the bot')
            print('   3. Test again from the dashboard Settings page')
            return bot_info
        else:
            print('❌ Failed to get bot information')
            return None
    except Exception as e:
        print(f'❌ Error: {e}')
        return None

if __name__ == "__main__":
    get_bot_info()