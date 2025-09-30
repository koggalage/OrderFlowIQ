"""Telegram notification system for SMC signals."""

import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Union
import requests
from urllib.parse import quote
import pytz

from smc_signals.config import get_settings
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


class TelegramNotifier:
    """Telegram notification handler using Bot API."""
    
    def __init__(self, bot_token: Optional[str] = None, recipients: Optional[str] = None):
        """Initialize Telegram notifier.
        
        Args:
            bot_token: Telegram bot token (optional, uses config if not provided)
            recipients: Comma-separated recipients (optional, uses config if not provided)
        """
        settings = get_settings()
        
        self.bot_token = bot_token or settings.telegram_bot_token
        self.recipients = recipients or settings.telegram_recipients
        self.timeout = settings.telegram_timeout
        self.enabled = bool(self.bot_token and self.recipients and settings.telegram_enabled)
        
        if not self.enabled:
            logger.info("Telegram notifications disabled (missing token/recipients or disabled in config)")
    
    @property
    def api_url(self) -> str:
        """Get Telegram Bot API base URL."""
        return f"https://api.telegram.org/bot{self.bot_token}"
    
    def get_recipient_list(self) -> List[str]:
        """Parse recipients string into list."""
        if not self.recipients:
            return []
        
        recipients = []
        for recipient in self.recipients.split(","):
            recipient = recipient.strip()
            if recipient:
                recipients.append(recipient)
        
        return recipients
    
    def send_message(
        self,
        message: str,
        parse_mode: str = "Markdown",
        disable_web_page_preview: bool = True,
        disable_notification: bool = False
    ) -> Dict[str, bool]:
        """Send message to all configured recipients.
        
        Args:
            message: Message text to send
            parse_mode: Message parsing mode (Markdown/HTML)
            disable_web_page_preview: Disable link previews
            disable_notification: Send silently
            
        Returns:
            Dictionary mapping recipient to success status
        """
        if not self.enabled:
            logger.warning("Telegram notifications not enabled")
            return {}
        
        recipients = self.get_recipient_list()
        if not recipients:
            logger.warning("No Telegram recipients configured")
            return {}
        
        results = {}
        
        for recipient in recipients:
            try:
                success = self._send_to_recipient(
                    recipient=recipient,
                    message=message,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_web_page_preview,
                    disable_notification=disable_notification
                )
                results[recipient] = success
                
            except Exception as e:
                logger.error(f"Failed to send message to {recipient}: {e}")
                results[recipient] = False
        
        success_count = sum(results.values())
        total_count = len(results)
        
        logger.info(f"Telegram notification sent to {success_count}/{total_count} recipients")
        
        return results
    
    def _send_to_recipient(
        self,
        recipient: str,
        message: str,
        parse_mode: str,
        disable_web_page_preview: bool,
        disable_notification: bool
    ) -> bool:
        """Send message to a specific recipient.
        
        Args:
            recipient: Chat ID or @channel
            message: Message text
            parse_mode: Parsing mode
            disable_web_page_preview: Disable previews
            disable_notification: Silent notification
            
        Returns:
            True if successful, False otherwise
        """
        url = f"{self.api_url}/sendMessage"
        
        payload = {
            "chat_id": recipient,
            "text": message,
            "parse_mode": parse_mode,
            "disable_web_page_preview": disable_web_page_preview,
            "disable_notification": disable_notification
        }
        
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    logger.debug(f"Message sent successfully to {recipient}")
                    return True
                else:
                    error_desc = result.get("description", "Unknown error")
                    logger.error(f"Telegram API error for {recipient}: {error_desc}")
                    return False
            else:
                logger.error(f"HTTP error {response.status_code} for {recipient}: {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout sending message to {recipient}")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error for {recipient}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error for {recipient}: {e}")
            return False
    
    def send_signal_notification(self, signal: Dict) -> Dict[str, bool]:
        """Send notification for a new trading signal.
        
        Args:
            signal: Signal dictionary from database
            
        Returns:
            Dictionary mapping recipient to success status
        """
        message = self._format_signal_message(signal)
        return self.send_message(message)
    
    def send_test_notification(self) -> Dict[str, bool]:
        """Send a test notification.
        
        Returns:
            Dictionary mapping recipient to success status
        """
        message = self._format_test_message()
        return self.send_message(message)
    
    def _format_signal_message(self, signal: Dict) -> str:
        """Format signal data into Telegram message.
        
        Args:
            signal: Signal dictionary
            
        Returns:
            Formatted message string
        """
        # Determine emoji based on direction and confidence
        direction_emoji = "🟢" if signal["direction"] == "LONG" else "🔴"
        
        confidence = signal["confidence"]
        if confidence >= 90:
            confidence_emoji = "🔥"
        elif confidence >= 80:
            confidence_emoji = "⭐"
        elif confidence >= 70:
            confidence_emoji = "✅"
        else:
            confidence_emoji = "⚠️"
        
        # Format risk-reward
        rr = signal["risk_reward"]
        rr_emoji = "💎" if rr >= 2.5 else "💰" if rr >= 2.0 else "📈"
        
        # Session emoji
        session_emojis = {
            "LONDON": "🇬🇧",
            "NY": "🇺🇸", 
            "TOKYO": "🇯🇵",
            "SYDNEY": "🇦🇺"
        }
        session_emoji = session_emojis.get(signal.get("session", ""), "🌍")
        
        # Build message
        message = f"""🚨 *SMC Signal Alert* {confidence_emoji}

{direction_emoji} *{signal['symbol']}* {signal['direction']}
{session_emoji} {signal.get('session', 'Unknown')} Session

📊 *Entry*: `{signal['entry_price']:.5f}`
🛑 *Stop Loss*: `{signal['stop_loss']:.5f}`
🎯 *Take Profit*: `{signal['take_profit']:.5f}`
{rr_emoji} *Risk:Reward*: `{rr:.1f}`

{confidence_emoji} *Confidence*: `{confidence:.1f}%`
📈 *Quality Score*: `{signal.get('quality_score', 0):.1f}`
🏆 *Rank*: `#{signal.get('rank', '?')}`

🔍 *Setup*: {signal.get('setup_type', 'Unknown')}
📊 *Structure*: {signal.get('market_structure', 'Unknown')}
⚖️ *Confluence*: `{signal.get('confluence_score', 0):.2f}`

🤖 *Model*: `{signal.get('model_version', 'Unknown')}`"""

        # Add reasoning if available
        if signal.get("reasoning"):
            message += f"\n💡 *Reasoning*: {signal['reasoning']}"
        
        # Add timestamp in Singapore timezone
        created_at = signal.get("created_at") or signal.get("generated_at")
        if isinstance(created_at, str):
            try:
                # Try to parse as ISO format
                if 'T' in created_at:
                    created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                else:
                    created_at = datetime.fromisoformat(created_at)
            except:
                created_at = None
        
        if created_at:
            # Convert to Singapore timezone
            singapore_tz = pytz.timezone('Asia/Singapore')
            if created_at.tzinfo is None:
                # Assume UTC if no timezone info
                created_at = pytz.UTC.localize(created_at)
            singapore_time = created_at.astimezone(singapore_tz)
            timestamp = singapore_time.strftime("%Y-%m-%d %H:%M SGT")
            message += f"\n\n⏰ Generated: `{timestamp}`"
        else:
            # Fallback to current Singapore time
            singapore_tz = pytz.timezone('Asia/Singapore')
            current_singapore = datetime.now(singapore_tz)
            timestamp = current_singapore.strftime("%Y-%m-%d %H:%M SGT")
            message += f"\n\n⏰ Generated: `{timestamp}`"
        
        # Add disclaimer
        message += "\n\n⚠️ *Risk Warning*: Trading involves substantial risk. Past performance does not guarantee future results."
        
        return message
    
    def _format_test_message(self) -> str:
        """Format test notification message.
        
        Returns:
            Formatted test message
        """
        singapore_tz = pytz.timezone('Asia/Singapore')
        timestamp = datetime.now(singapore_tz).strftime("%Y-%m-%d %H:%M:%S SGT")
        
        message = f"""🧪 *SMC Signals Test Notification*

✅ Telegram integration is working correctly!

🤖 System: OrderFlowIQ SMC Signals v2.0
⏰ Time: `{timestamp}`
📡 Status: All systems operational
🌏 Timezone: Singapore (SGT)

This is a test message to verify your Telegram notification setup.

#OrderFlowIQ #SMCSignals #Test"""
        
        return message
    
    def check_bot_info(self) -> Optional[Dict]:
        """Get bot information to verify token.
        
        Returns:
            Bot info dictionary or None if failed
        """
        if not self.bot_token:
            return None
        
        url = f"{self.api_url}/getMe"
        
        try:
            response = requests.get(url, timeout=self.timeout)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    return result.get("result")
                else:
                    logger.error(f"Bot info error: {result.get('description')}")
                    return None
            else:
                logger.error(f"HTTP error getting bot info: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting bot info: {e}")
            return None
    
    def validate_configuration(self) -> Dict[str, Union[bool, str, List[str]]]:
        """Validate Telegram configuration.
        
        Returns:
            Validation results dictionary
        """
        results = {
            "enabled": self.enabled,
            "has_token": bool(self.bot_token),
            "has_recipients": bool(self.recipients),
            "recipients": self.get_recipient_list(),
            "bot_info": None,
            "valid": False,
            "errors": []
        }
        
        if not self.bot_token:
            results["errors"].append("No bot token configured")
        
        if not self.recipients:
            results["errors"].append("No recipients configured")
        
        if self.bot_token:
            bot_info = self.check_bot_info()
            if bot_info:
                results["bot_info"] = bot_info
                results["valid"] = bool(self.recipients)
            else:
                results["errors"].append("Invalid bot token or API error")
        
        return results


# Global notifier instance
_notifier: Optional[TelegramNotifier] = None


def get_notifier() -> TelegramNotifier:
    """Get global notifier instance."""
    global _notifier
    if _notifier is None:
        _notifier = TelegramNotifier()
    return _notifier


def reset_notifier() -> None:
    """Reset notifier instance (useful for config changes)."""
    global _notifier
    _notifier = None


def send_signal_notification(signal: Dict) -> bool:
    """Send notification for a new signal.
    
    Args:
        signal: Signal dictionary
        
    Returns:
        True if sent successfully to at least one recipient
    """
    notifier = get_notifier()
    
    if not notifier.enabled:
        return False
    
    results = notifier.send_signal_notification(signal)
    return any(results.values())


def send_test_notification() -> Dict[str, bool]:
    """Send test notification to all recipients.
    
    Returns:
        Dictionary mapping recipient to success status
    """
    notifier = get_notifier()
    return notifier.send_test_notification()