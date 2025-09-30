# Telegram Setup Instructions for OrderFlowIQ

## 🤖 Bot Setup (Already Done)
Your bot token `7370740894:AAGevJ7eJJZpb2RiBLhpGqoI7D2c-9D0EGs` is already configured in the system.

## 📱 Chat Setup Instructions

### Step 1: Add Bot to Your Chat/Channel
1. Open Telegram and navigate to your chat/channel with ID `-1002637473318`
2. Add the bot to this chat:
   - **For Groups**: Invite the bot as a member
   - **For Channels**: Add the bot as an administrator

### Step 2: Grant Necessary Permissions
The bot needs these permissions to send messages:
- ✅ **Send Messages** (required)
- ✅ **Send Media** (optional, for charts)
- ✅ **Use Inline Bots** (optional, for interactive features)

### Step 3: Test the Connection
1. Open the OrderFlowIQ dashboard at: http://localhost:8501
2. Go to **Settings** page
3. Click the **🧪 Test Telegram** button
4. You should receive a test notification in your chat

## 🔧 Current Configuration
- **Bot Token**: `7370740894:AAGevJ7eJJZ...` ✅ Configured
- **Chat ID**: `-1002637473318` ✅ Configured
- **Status**: ⚠️ Authorization needed (add bot to chat)

## 📊 Signal Notifications
Once properly configured, you'll receive:
- 🚨 **Real-time alerts** for high-quality signals (70%+ confidence)
- 📈 **Complete trade details** (entry, SL, TP, R:R ratio)
- 🤖 **ML confidence scores** and reasoning
- ⏰ **Timestamp** and session information

## 🛠️ Troubleshooting

### Error 401: Unauthorized
- **Cause**: Bot hasn't been added to the chat or lacks permissions
- **Solution**: Follow Steps 1-2 above to add the bot properly

### Error 403: Forbidden
- **Cause**: Bot was removed or chat settings block bots
- **Solution**: Re-add the bot and check chat settings

### No Messages Received
- **Cause**: Notifications might be disabled or bot muted
- **Solution**: Check notification settings in Telegram

## 🔄 Next Steps
1. Add the bot to your chat/channel
2. Test using the dashboard Settings page
3. Generate new signals to see live notifications
4. Enjoy automated SMC signal alerts! 🎯

---

**Note**: Once the bot authorization is fixed, all signals with 70%+ confidence will automatically trigger Telegram notifications with complete trading details and professional formatting.