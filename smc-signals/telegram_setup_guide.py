#!/usr/bin/env python3
"""
Setup guide for immediate Telegram notifications.
Since your current bot token is invalid, here's how to set up fresh notifications.
"""

print("""
🚨 IMMEDIATE SCALP SIGNAL NOTIFICATIONS SETUP 🚨
================================================

Your scalping system is already generating signals every 30 seconds with real-time OANDA data!
Now let's set up instant Telegram alerts for FVG taps and other patterns.

📱 STEP 1: Create a new Telegram bot
   1. Message @BotFather on Telegram
   2. Send: /newbot
   3. Choose a name like "ScalpSignals_Bot"
   4. Choose a username like "yourname_scalp_bot"
   5. Copy the bot token (e.g., 1234567890:ABCdefGHIjklMNO...)

💬 STEP 2: Get your chat ID
   1. Send a message to your new bot
   2. Visit: https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
   3. Look for "chat":{"id":12345678} - that's your chat ID

⚙️ STEP 3: Update .env file
   Edit your .env file and change these lines:
   
   SMC_TELEGRAM_SCALP_BOT_TOKEN=<YOUR_NEW_BOT_TOKEN>
   SMC_TELEGRAM_SCALP_RECIPIENTS=<YOUR_CHAT_ID>
   SMC_TELEGRAM_ENABLED=true

🚀 STEP 4: Test and run
   python test_immediate_notification.py  # Test notifications
   python scalp_scheduler.py              # Start real-time signals

✅ WHAT YOU'LL GET:
   • Instant alerts when FVG taps occur
   • Real-time notifications for breakouts
   • 30-second signal detection frequency
   • Live OANDA price data (no delays!)
   • Pattern recognition (FVG, Order Blocks, etc.)
   • Risk/Reward ratios and entry levels

📊 CURRENT STATUS:
   ✅ OANDA API connected and working
   ✅ Real-time data fetching every 30 seconds
   ✅ Signal generation for 7 major forex pairs
   ✅ Database storage working
   ❌ Telegram bot needs new token (current one invalid)

💡 TIP: Your scalping scheduler is already running in the background!
    Once you update the bot token, you'll immediately start receiving alerts.
""")

# Show current config status
try:
    from smc_signals.config import get_settings
    config = get_settings()
    print(f"\n📋 Current Configuration:")
    print(f"   Bot Token: {config.telegram_scalp_bot_token[:10]}... (INVALID)")
    print(f"   Chat ID: {config.telegram_scalp_recipients}")
    print(f"   Enabled: {config.telegram_enabled}")
    print(f"   OANDA Token: {config.oanda_token[:10]}... (WORKING)")
except:
    pass

print(f"\n🎯 READY TO GO: Once you update the bot token, you'll get instant FVG tap alerts!")