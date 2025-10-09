import requests

print('🔍 Testing SCALP Bot Configuration...')
print('=' * 45)

bot_token = '8298203935:AAGcQgp3XJ4nw8ZQiGCo_akW5-v07pyt9J0'
chat_id = '-4863036254'

# Test bot info
print('1. Testing bot token...')
try:
    url = f'https://api.telegram.org/bot{bot_token}/getMe'
    response = requests.get(url)
    if response.status_code == 200:
        bot_info = response.json()
        result = bot_info['result']
        print(f'   ✅ Bot: @{result["username"]}')
        print(f'   📝 Name: {result["first_name"]}')
    else:
        print(f'   ❌ Bot token error: {response.text}')
except Exception as e:
    print(f'   ❌ Bot test error: {e}')

# Test chat access
print('\n2. Testing chat access...')
try:
    url = f'https://api.telegram.org/bot{bot_token}/getChat'
    data = {'chat_id': chat_id}
    response = requests.post(url, data=data)
    if response.status_code == 200:
        chat_info = response.json()
        result = chat_info['result']
        print(f'   ✅ Chat found: {result["title"]}')
        print(f'   📊 Type: {result["type"]}')
    else:
        print(f'   ❌ Chat access error: {response.status_code}')
        print(f'   📝 Response: {response.text}')
        
except Exception as e:
    print(f'   ❌ Chat test error: {e}')

# Test sending a message
print('\n3. Testing message sending...')
try:
    url = f'https://api.telegram.org/bot{bot_token}/sendMessage'
    data = {
        'chat_id': chat_id,
        'text': '🧪 SCALP Bot Test Message - Configuration Check!'
    }
    response = requests.post(url, data=data)
    if response.status_code == 200:
        print('   ✅ Test message sent successfully!')
    else:
        print(f'   ❌ Message failed: {response.status_code}')
        print(f'   📝 Response: {response.text}')
        
except Exception as e:
    print(f'   ❌ Message test error: {e}')