# 🤖 Telegram Bot Setup - Manual Instructions

## ⚠️ Current Issue
The bot token appears to be unauthorized (401 error). This could mean:
1. The token has been revoked
2. The bot has been deleted
3. There's a token configuration issue

## 🔧 Solution Steps

### Option 1: Use Existing Bot (if token is valid)
If you have the correct bot username:
1. **Open Telegram**
2. **Search for your bot** (usually something like @OrderFlowIQBot or similar)
3. **Start conversation**: Send `/start` to the bot
4. **Test from dashboard**: Go to Settings → Click "🧪 Test Telegram"

### Option 2: Create New Bot (Recommended)
1. **Open Telegram** and search for `@BotFather`
2. **Send `/newbot`** to BotFather
3. **Choose bot name**: e.g., "OrderFlowIQ Signals"
4. **Choose username**: e.g., "OrderFlowIQ_Bot" (must end with 'bot')
5. **Copy the token** that BotFather provides
6. **Update .env file** with the new token

### Option 3: Quick Test with Your Current Setup
Your current configuration:
- **Chat ID**: `8201217801` (your personal chat)
- **Bot Token**: `7370740894:AAGevJ7eJJZ...`

## 📱 To Test Notifications

### Step 1: Start Conversation
1. Find the bot (search for the username from BotFather)
2. Send `/start` to initialize the conversation
3. You should see a welcome message

### Step 2: Test from Dashboard
1. Open: http://localhost:8501
2. Go to **Settings** page
3. Click **"🧪 Test Telegram"** button
4. Check your Telegram for the test message

### Step 3: Generate Real Signals
Once test works, generate signals:
```bash
cd smc-signals
python score.py --min-confidence 70 --save-to-db
```

## 🎯 Expected Notification Format

Once working, you'll receive messages like:
```
🚨 SMC Signal Alert ⭐

🟢 EURUSD=X LONG
🇬🇧 LONDON Session

📊 Entry: 1.05432
🛑 Stop Loss: 1.05132
🎯 Take Profit: 1.05732
💰 Risk:Reward: 2.0

⭐ Confidence: 75.5%
📈 Quality Score: 8.2
🏆 Rank: #1

🔍 Setup: BOS Continuation
📊 Structure: Bullish
⚖️ Confluence: 0.75

⏰ Generated: 2025-09-30 22:58 UTC

⚠️ Risk Warning: Trading involves substantial risk.
```

## 🛠️ Troubleshooting

### If Still Getting 401 Error:
1. **Verify bot exists**: Search for it in Telegram
2. **Check token**: Make sure it's exactly as provided by BotFather
3. **Create new bot**: Sometimes easier than troubleshooting

### If Test Button Works but No Real Signals:
- Check that signals have 70%+ confidence
- Verify .env configuration is loaded
- Check logs for Telegram errors

## 📞 Need Help?
1. Try the test button first
2. Check if you can find/message the bot manually
3. Create a new bot if needed
4. Update the token in `.env` file

The system is ready - just need the bot authorization! 🚀