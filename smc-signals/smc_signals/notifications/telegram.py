import logging
from datetime import datetime
from typing import List, Optional
import requests
from smc_signals.config import Settings

logger = logging.getLogger(__name__)

class TelegramNotifier:
    def __init__(self, config: Settings = None, signal_type: str = "SCALP"):
        if config is None:
            config = Settings()
        
        self.config = config
        self.signal_type = signal_type.upper()
        self.enabled = config.telegram_enabled
        
        # Configure bot based on signal type
        if self.signal_type == "SCALP":
            self.bot_token = config.telegram_scalp_bot_token or config.telegram_bot_token
            recipients = config.telegram_scalp_recipients or config.telegram_recipients
        elif self.signal_type == "SWING":
            self.bot_token = config.telegram_swing_bot_token or config.telegram_bot_token
            recipients = config.telegram_swing_recipients or config.telegram_recipients
        elif self.signal_type == "DAY":
            self.bot_token = config.telegram_day_bot_token or config.telegram_bot_token
            recipients = config.telegram_day_recipients or config.telegram_recipients
        else:
            # Default to legacy settings
            self.bot_token = config.telegram_bot_token
            recipients = config.telegram_recipients
        
        # Handle chat_id - if it's a list, take the first one
        if isinstance(recipients, list) and recipients:
            self.chat_id = recipients[0]
        elif isinstance(recipients, str):
            self.chat_id = recipients
        else:
            self.chat_id = None
        
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else ""
        
        if not self.bot_token or not self.chat_id:
            logger.warning(f"Telegram bot token or chat ID not configured for {self.signal_type} signals")
            self.enabled = False
    
    def send_test_notification(self) -> bool:
        if not self.enabled:
            return False
        try:
            current_time = datetime.now().strftime('%H:%M SGT')
            message = f"<b>SMC {self.signal_type} Signal Bot Test</b>\n\nConnection Successful!\n\n<b>Bot Status:</b> Active and Ready\n<b>Signal Type:</b> {self.signal_type}\n<b>Time:</b> {current_time}\n<b>System:</b> OrderFlowIQ SMC v2.0\n\nThis is a test message to verify your {self.signal_type} signal bot setup is working correctly."
            return self._send_message(message)
        except Exception as e:
            logger.error(f"Failed to send test notification for {self.signal_type}: {e}")
            return False
    
    def send_scalp_signals_formatted(self, signals) -> bool:
        """Send formatted scalp signals with all signals in one message as requested."""
        if not self.enabled or not signals:
            return False
        try:
            message = self._format_scalp_signals_professional(signals)
            return self._send_message(message)
        except Exception as e:
            logger.error(f"Failed to send formatted SCALP signals: {e}")
            return False

    def send_scalp_summary(self, signals) -> bool:
        if not self.enabled or not signals:
            return False
        try:
            message = self._format_scalp_summary(signals)
            return self._send_message(message)
        except Exception as e:
            logger.error(f"Failed to send SCALP summary: {e}")
            return False

    def send_day_summary(self, signals) -> bool:
        if not self.enabled or not signals:
            return False
        try:
            message = self._format_day_summary(signals)
            return self._send_message(message)
        except Exception as e:
            logger.error(f"Failed to send DAY summary: {e}")
            return False
    
    def send_scalp_signal(self, signal) -> bool:
        """Send immediate scalp signal notification for FVG taps and other patterns."""
        if not self.enabled:
            logger.warning(f"Telegram not enabled for {self.signal_type} signals")
            return False
            
        if not self.bot_token or not self.chat_id:
            logger.warning(f"Telegram bot token or chat ID not configured for {self.signal_type}")
            return False
            
        try:
            # Format immediate signal alert
            message = self._format_immediate_scalp_alert(signal)
            
            # Send message
            url = f"{self.api_url}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': 'HTML',
                'disable_web_page_preview': True
            }
            
            response = requests.post(url, json=data, timeout=self.config.telegram_timeout)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('ok'):
                    logger.info(f"✅ Sent immediate SCALP alert for {signal.get('symbol', 'Unknown')}")
                    return True
                else:
                    logger.error(f"Telegram API error: {result.get('description', 'Unknown error')}")
            else:
                logger.error(f"HTTP {response.status_code}: {response.text}")
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to send immediate SCALP signal: {e}")
            return False
    
    def _format_scalp_signals_professional(self, signals) -> str:
        """Format scalp signals exactly as requested by user."""
        if not signals:
            return "<b>No SCALP signals available</b>"
        
        # Get Singapore time for detection time
        from datetime import timezone, timedelta
        sg_tz = timezone(timedelta(hours=8))  # Singapore is UTC+8
        current_time = datetime.now(sg_tz)
        detection_time = current_time.strftime('%Y-%m-%d %H:%M:%S SGT')
        
        # Build header exactly as requested
        message_parts = [
            "⚡ SCALP TRADING SIGNALS ⚡",
            "",
            f"📅 Detection Time: {detection_time}",
            "⏰ Valid for: 15m",
            ""
        ]
        
        # Process each signal
        for i, signal in enumerate(signals, 1):
            symbol = signal.get('symbol', 'Unknown').replace('=X', '').replace('_X', '')
            direction = signal.get('direction', signal.get('signal', 'Unknown')).upper()
            
            # Get price values
            entry_price = signal.get('entry_price', 0)
            stop_loss = signal.get('stop_loss', 0)
            take_profit = signal.get('take_profit', 0)
            confidence = signal.get('confidence', 0) * 100 if signal.get('confidence', 0) <= 1 else signal.get('confidence', 0)
            pattern = signal.get('pattern', 'unknown')
            timeframe = signal.get('timeframe', '15m')
            
            # Calculate risk/reward details
            if entry_price and stop_loss:
                if direction == "LONG":
                    risk_pips = abs(entry_price - stop_loss)
                    reward_pips = abs(take_profit - entry_price) if take_profit else risk_pips * 2.5
                else:
                    risk_pips = abs(stop_loss - entry_price)
                    reward_pips = abs(entry_price - take_profit) if take_profit else risk_pips * 2.5
                
                # Calculate pip values based on pair
                if symbol in ['EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD', 'USDCAD', 'USDCHF']:
                    risk_display = risk_pips * 10000
                    reward_display = reward_pips * 10000
                    rr_ratio = reward_pips / risk_pips if risk_pips > 0 else 2.5
                elif symbol in ['USDJPY']:
                    risk_display = risk_pips * 100
                    reward_display = reward_pips * 100
                    rr_ratio = reward_pips / risk_pips if risk_pips > 0 else 2.5
                else:
                    risk_display = risk_pips * 10000
                    reward_display = reward_pips * 10000
                    rr_ratio = reward_pips / risk_pips if risk_pips > 0 else 2.5
            else:
                risk_display = 0
                reward_display = 0
                rr_ratio = 2.5
            
            # Generate detailed analysis based on pattern and price levels
            analysis_text = self._generate_pattern_analysis(signal, entry_price, pattern, direction, timeframe)
            
            # Format signal entry exactly as requested
            signal_entry = f"""#{i} {symbol} {direction}
📊 Entry: {entry_price:.5f} | SL: {stop_loss:.5f} | TP: {take_profit:.5f}
📈 RR: 1:{rr_ratio:.1f} | Risk: {risk_display:.1f} pips | Reward: {reward_display:.1f} pips
🎯 Confidence: {confidence:.1f}% | Pattern: {pattern} | TF: {timeframe}
💡 Analysis: {analysis_text}"""
            
            message_parts.append(signal_entry)
            if i < len(signals):  # Add spacing between signals
                message_parts.append("")
        
        # Add footer exactly as requested
        message_parts.extend([
            "",
            "⚡ OrderFlowIQ SCALP v3.0 | OANDA 🔴 Demo"
        ])
        
        return "\n".join(message_parts)
    
    def _generate_pattern_analysis(self, signal, entry_price, pattern, direction, timeframe):
        """Generate detailed analysis text for each pattern with exact price levels."""
        symbol = signal.get('symbol', 'Unknown').replace('=X', '').replace('_X', '')
        
        # Get any additional signal data for price levels
        fvg_level = signal.get('fvg_level', entry_price)
        support_level = signal.get('support_level', entry_price)
        resistance_level = signal.get('resistance_level', entry_price)
        liquidity_level = signal.get('liquidity_level', entry_price)
        
        # Pattern-specific analysis with exact price levels
        pattern_lower = pattern.lower()
        
        if 'fvg' in pattern_lower:
            return f"FVG tap at {fvg_level:.5f} with {'bullish' if direction == 'LONG' else 'bearish'} continuation on {timeframe}"
        elif 'double_top' in pattern_lower:
            return f"Double top rejection at {resistance_level:.5f} with bearish momentum on {timeframe}"
        elif 'double_bottom' in pattern_lower:
            return f"Double bottom support at {support_level:.5f} with bullish reversal on {timeframe}"
        elif 'liquidity' in pattern_lower:
            return f"Liquidity sweep at {liquidity_level:.5f} with smart money {'accumulation' if direction == 'LONG' else 'distribution'} on {timeframe}"
        elif 'breaker' in pattern_lower:
            return f"Breaker block activation at {entry_price:.5f} with institutional {'buying' if direction == 'LONG' else 'selling'} on {timeframe}"
        elif 'inside_bar' in pattern_lower:
            return f"Inside bar breakout at {entry_price:.5f} with momentum continuation on {timeframe}"
        elif 'nr4' in pattern_lower:
            return f"NR4 compression break at {entry_price:.5f} with volatility expansion on {timeframe}"
        elif 'bos' in pattern_lower:
            return f"Break of structure at {entry_price:.5f} with trend {'acceleration' if direction == 'LONG' else 'continuation'} on {timeframe}"
        elif 'choch' in pattern_lower:
            return f"Change of character at {entry_price:.5f} with market structure shift on {timeframe}"
        elif 'order_block' in pattern_lower:
            return f"Order block mitigated at {entry_price:.5f} with institutional flow on {timeframe}"
        elif 'fair_value_gap' in pattern_lower:
            return f"Fair value gap filled at {entry_price:.5f} with price imbalance correction on {timeframe}"
        elif 'swing_high' in pattern_lower or 'swing_low' in pattern_lower:
            return f"Swing point test at {entry_price:.5f} with key level {'hold' if direction == 'LONG' else 'break'} on {timeframe}"
        elif 'engulfing' in pattern_lower:
            return f"Engulfing pattern at {entry_price:.5f} with strong {'bullish' if direction == 'LONG' else 'bearish'} reversal on {timeframe}"
        elif 'hammer' in pattern_lower or 'doji' in pattern_lower:
            return f"Reversal candlestick at {entry_price:.5f} with momentum shift signal on {timeframe}"
        else:
            return f"SMC pattern at {entry_price:.5f} with {'bullish' if direction == 'LONG' else 'bearish'} structure on {timeframe}"

    def _format_immediate_scalp_alert(self, signal) -> str:
        """Format an immediate scalp signal alert with FVG/pattern details."""
        from datetime import timezone, timedelta
        
        # Get current Singapore time
        sg_tz = timezone(timedelta(hours=8))
        alert_time = datetime.now(sg_tz).strftime('%H:%M:%S SGT')
        
        # Extract signal details
        symbol = signal.get('symbol', 'Unknown').replace('=X', '')
        direction = signal.get('direction', signal.get('signal_type', 'Unknown')).upper()
        confidence = signal.get('confidence', 0) * 100  # Convert to percentage
        entry_price = signal.get('entry_price', 0)
        pattern = signal.get('pattern', 'SCALP_SETUP')
        timeframe = signal.get('timeframe', '15m')
        
        # Get stop loss and take profit
        stop_loss = signal.get('stop_loss', 0)
        take_profit = signal.get('take_profit', 0)
        
        # Calculate risk-reward if available
        rr_ratio = signal.get('risk_reward', signal.get('rr_ratio', 0))
        
        # Determine direction emoji
        direction_emoji = "🟢" if direction in ["LONG", "BUY"] else "🔴"
        
        # Pattern-specific emoji
        pattern_emoji = "⚡" if "FVG" in pattern.upper() else "📊"
        
        # Format price values based on instrument
        entry_str = f"{entry_price:.5f}" if entry_price < 10 else f"{entry_price:.3f}"
        sl_str = f"{stop_loss:.5f}" if stop_loss < 10 else f"{stop_loss:.3f}"
        tp_str = f"{take_profit:.5f}" if take_profit < 10 else f"{take_profit:.3f}"
        
        # Calculate risk and reward in pips
        if entry_price and stop_loss:
            if direction == "LONG":
                risk_pips = abs(entry_price - stop_loss)
                reward_pips = abs(take_profit - entry_price) if take_profit else risk_pips * 2.5
            else:
                risk_pips = abs(stop_loss - entry_price)
                reward_pips = abs(entry_price - take_profit) if take_profit else risk_pips * 2.5
            
            # Calculate pip display based on pair
            if symbol in ['EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD', 'USDCAD', 'USDCHF']:
                risk_display = risk_pips * 10000
                reward_display = reward_pips * 10000
            elif symbol in ['USDJPY']:
                risk_display = risk_pips * 100
                reward_display = reward_pips * 100
            else:
                risk_display = risk_pips * 10000
                reward_display = reward_pips * 10000
        else:
            risk_display = 0
            reward_display = 0
        
        # Generate analysis text
        analysis_text = self._generate_pattern_analysis(signal, entry_price, pattern, direction, timeframe)
        
        # Create alert message using same format as main signals
        alert = f"""⚡ SCALP TRADING SIGNALS ⚡

� Detection Time: {datetime.now(sg_tz).strftime('%Y-%m-%d %H:%M:%S SGT')}
⏰ Valid for: 15m

#1 {symbol} {direction}
📊 Entry: {entry_price:.5f} | SL: {stop_loss:.5f} | TP: {take_profit:.5f}
� RR: 1:{rr_ratio:.1f} | Risk: {risk_display:.1f} pips | Reward: {reward_display:.1f} pips
🎯 Confidence: {confidence:.1f}% | Pattern: {pattern} | TF: {timeframe}
💡 Analysis: {analysis_text}

⚡ OrderFlowIQ SCALP v3.0 | OANDA 🔴 Demo"""
        
        return alert
    
    def _format_scalp_summary(self, signals) -> str:
        """Format SCALP signals into the same format as DAY trading messages."""
        if not signals:
            return "<b>No SCALP signals available</b>"
        
        # Get Singapore time for detection time and calculate validity
        from datetime import timezone, timedelta
        sg_tz = timezone(timedelta(hours=8))  # Singapore is UTC+8
        current_time = datetime.now(sg_tz)
        detection_time = current_time.strftime('%Y-%m-%d %H:%M:%S SGT')
        
        # Calculate validity period (SCALP signals valid for 15 minutes - matches schedule)
        validity_minutes = 15
        validity_text = f"{validity_minutes}m"
        
        # Create detailed breakdown for ALL signals (same format as DAY)
        signal_details = []
        for i, signal in enumerate(signals, 1):
            symbol = signal['symbol'].replace('=X', '').replace('_X', '')
            direction = signal.get('direction', signal.get('signal', 'Unknown'))
            confidence = signal.get('confidence', 0)
            entry_price = signal.get('entry_price', 0)
            stop_loss = signal.get('stop_loss', 0)
            take_profit = signal.get('take_profit', 0)
            # Get RR ratio with fallback to risk_reward field
            rr_ratio = signal.get('rr_ratio', signal.get('risk_reward', 0))
            pattern = signal.get('pattern', 'SCALP')
            timeframe = signal.get('timeframe', '15m')
            reasoning = signal.get('reasoning', 'Quick scalping opportunity with 1H context and 15M execution')
            
            # Calculate pips/dollars for different instruments (same logic as DAY)
            if symbol in ['EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD']:
                pip_multiplier = 10000
                unit = 'pips'
            elif symbol in ['USDJPY']:
                pip_multiplier = 100
                unit = 'pips'
            elif symbol in ['USDCAD', 'USDCHF']:
                pip_multiplier = 10000
                unit = 'pips'
            elif 'GC' in symbol:  # Gold futures
                pip_multiplier = 10
                unit = '$'
            elif 'BZ' in symbol:  # Oil futures
                pip_multiplier = 1
                unit = '$'
            else:
                pip_multiplier = 1
                unit = 'pts'
            
            if entry_price and stop_loss:
                if direction == "LONG":
                    sl_amount = abs(entry_price - stop_loss) * pip_multiplier
                    tp_amount = abs(take_profit - entry_price) * pip_multiplier if take_profit else sl_amount * rr_ratio if rr_ratio else 0
                else:
                    sl_amount = abs(stop_loss - entry_price) * pip_multiplier
                    tp_amount = abs(entry_price - take_profit) * pip_multiplier if take_profit else sl_amount * rr_ratio if rr_ratio else 0
            else:
                sl_amount = 0
                tp_amount = 0
            
            detail = f"""<b>#{i} {symbol} {direction}</b>
📊 <b>Entry:</b> {entry_price:.5f} | <b>SL:</b> {stop_loss:.5f} | <b>TP:</b> {take_profit:.5f}
📈 <b>RR:</b> 1:{rr_ratio:.1f} | <b>Risk:</b> {sl_amount:.1f} {unit} | <b>Reward:</b> {tp_amount:.1f} {unit}
🎯 <b>Confidence:</b> {confidence:.1f}% | <b>Pattern:</b> {pattern} | <b>TF:</b> {timeframe}
💡 <b>Analysis:</b> {reasoning[:100]}{'...' if len(reasoning) > 100 else ''}"""
            
            signal_details.append(detail)
        
        # Build message with header and footer (same format as DAY)
        header = f"⚡ <b>SCALP TRADING SIGNALS</b> ⚡\n\n📅 <b>Detection Time:</b> {detection_time}\n⏰ <b>Valid for:</b> {validity_text}\n\n"
        footer = f"\n\n<b>⚡ OrderFlowIQ SCALP v2.0</b> | <b>🔴 LIVE</b>"
        
        # Check if we need to split the message due to Telegram's 4096 character limit
        full_message = header + "\n\n".join(signal_details) + footer
        
        if len(full_message) <= 4000:  # Leave some buffer
            return full_message
        else:
            # If message is too long, show fewer signals but keep same format
            max_signals = 3  # Start with 3 signals to ensure we stay under limit
            while max_signals > 0:
                limited_details = signal_details[:max_signals]
                test_message = header + "\n\n".join(limited_details) + footer
                if len(test_message) <= 4000:
                    return test_message
                max_signals -= 1
            
            # If still too long, return just header with count
            return header + f"<b>{len(signals)} signals detected - check dashboard for details</b>" + footer
    
    def _format_swing_summary(self, signals) -> str:
        if not signals:
            return "<b>No SWING signals available</b>"
        
        signal_count = len(signals)
        long_count = 0
        short_count = 0
        total_confidence = 0
        
        for s in signals:
            direction = s.get('direction', s.get('signal', 'Unknown'))
            confidence = s.get('confidence', 0)
            
            if direction == "LONG":
                long_count += 1
            else:
                short_count += 1
            total_confidence += confidence
        
        avg_confidence = total_confidence / signal_count if signal_count > 0 else 0
        
        # Get Singapore time for detection time
        from datetime import timezone, timedelta
        sg_tz = timezone(timedelta(hours=8))  # Singapore is UTC+8
        detection_time = datetime.now(sg_tz).strftime('%Y-%m-%d %H:%M:%S SGT')
        current_time = datetime.now(sg_tz).strftime('%H:%M SGT')
        
        # Create summary table
        table_rows = []
        for signal in signals[:5]:
            symbol = signal['symbol'].replace('=X', '').replace('_X', '')[:9].ljust(9)
            direction = signal.get('direction', signal.get('signal', 'Unknown'))
            confidence = signal.get('confidence', 0)
            
            signal_dir = direction[:6].ljust(6)
            conf_str = f"{confidence:.0f}%".rjust(7)
            table_rows.append(f"   {symbol} {signal_dir} {conf_str}")
        
        table = f"<pre>\n   SYMBOL    SIGNAL CONF   \n   -------------------------\n" + "\n".join(table_rows) + "\n   -------------------------\n</pre>"
        
        # Create detailed breakdown for each signal (SWING format)
        signal_details = []
        for i, signal in enumerate(signals[:3], 1):  # Show details for up to 3 signals
            symbol = signal['symbol'].replace('=X', '').replace('_X', '')
            direction = signal.get('direction', signal.get('signal', 'Unknown'))
            confidence = signal.get('confidence', 0)
            entry_price = signal.get('entry_price', 0)
            stop_loss = signal.get('stop_loss', 0)
            take_profit = signal.get('take_profit', 0)
            # Get RR ratio with fallback to risk_reward field
            rr_ratio = signal.get('rr_ratio', signal.get('risk_reward', 0))
            pattern = signal.get('pattern', 'SWING')
            timeframe = signal.get('timeframe', '15m')
            reasoning = signal.get('reasoning', 'Smart Money Concepts swing pattern with institutional confirmation')
            
            # Calculate pips for major pairs
            if symbol in ['EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD']:
                pip_multiplier = 10000
            elif symbol in ['USDJPY']:
                pip_multiplier = 100
            elif symbol in ['USDCAD', 'USDCHF']:
                pip_multiplier = 10000
            else:
                pip_multiplier = 1
            
            if entry_price and stop_loss:
                if direction == "LONG":
                    sl_pips = abs(entry_price - stop_loss) * pip_multiplier
                    tp_pips = abs(take_profit - entry_price) * pip_multiplier if take_profit else sl_pips * rr_ratio if rr_ratio else 0
                else:
                    sl_pips = abs(stop_loss - entry_price) * pip_multiplier
                    tp_pips = abs(entry_price - take_profit) * pip_multiplier if take_profit else sl_pips * rr_ratio if rr_ratio else 0
            else:
                sl_pips = 0
                tp_pips = 0
            
            detail = f"""<b>Signal #{i}: {symbol} {direction}</b>
📊 <b>Entry:</b> {entry_price:.5f} | <b>SL:</b> {stop_loss:.5f} | <b>TP:</b> {take_profit:.5f}
📈 <b>RR:</b> 1:{rr_ratio:.1f} | <b>SL:</b> {sl_pips:.1f} pips | <b>TP:</b> {tp_pips:.1f} pips
🎯 <b>Confidence:</b> {confidence:.1f}% | <b>Pattern:</b> {pattern} | <b>TF:</b> {timeframe}
💡 <b>Reasoning:</b> {reasoning[:100]}{'...' if len(reasoning) > 100 else ''}"""
            
            signal_details.append(detail)
        
        # Build final message (SWING format)
        header = f"📈 <b>SWING SIGNALS DETECTED</b> 📈\n\n📅 <b>Detection Time:</b> {detection_time}\n\n"
        
        summary = f"<b>{signal_count} Active Signals</b> | <b>{current_time}</b>\n<b>{long_count} LONG</b>  <b>{short_count} SHORT</b>  <b>{avg_confidence:.1f}% Avg</b>\n\n{table}\n\n"
        
        details_section = "<b>📋 SIGNAL DETAILS:</b>\n\n" + "\n\n".join(signal_details)
        
        if len(signals) > 3:
            details_section += f"\n\n<i>... and {len(signals) - 3} more signals in dashboard</i>"
        
        footer = f"\n\n<b>📊 SMC SWING Engine v2.0</b> | <b>🔵 LIVE</b>"
        
        message = header + summary + details_section + footer
        
        return message
    
    def _format_day_summary(self, signals) -> str:
        """Format DAY signals into comprehensive messages showing all signal details."""
        if not signals:
            return "<b>No DAY signals available</b>"
        
        # Get Singapore time for detection time and calculate validity
        from datetime import timezone, timedelta
        sg_tz = timezone(timedelta(hours=8))  # Singapore is UTC+8
        current_time = datetime.now(sg_tz)
        detection_time = current_time.strftime('%Y-%m-%d %H:%M:%S SGT')
        
        # Calculate validity period (DAY signals valid for 60 minutes - matches hourly schedule)
        validity_end = current_time + timedelta(minutes=60)
        validity_minutes = 60
        
        validity_text = f"{validity_minutes}m"
        
        # Create detailed breakdown for ALL signals
        signal_details = []
        for i, signal in enumerate(signals, 1):
            symbol = signal['symbol'].replace('=X', '').replace('_X', '')
            direction = signal.get('direction', signal.get('signal', 'Unknown'))
            confidence = signal.get('confidence', 0)
            entry_price = signal.get('entry_price', 0)
            stop_loss = signal.get('stop_loss', 0)
            take_profit = signal.get('take_profit', 0)
            # Get RR ratio with fallback to risk_reward field
            rr_ratio = signal.get('rr_ratio', signal.get('risk_reward', 0))
            pattern = signal.get('pattern', 'DAY')
            timeframe = signal.get('timeframe', '1h')
            reasoning = signal.get('reasoning', 'Multi-timeframe confluence with institutional pattern confirmation')
            
            # Calculate pips/dollars for different instruments
            if symbol in ['EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD']:
                pip_multiplier = 10000
                unit = 'pips'
            elif symbol in ['USDJPY']:
                pip_multiplier = 100
                unit = 'pips'
            elif symbol in ['USDCAD', 'USDCHF']:
                pip_multiplier = 10000
                unit = 'pips'
            elif 'GC' in symbol:  # Gold futures
                pip_multiplier = 10
                unit = '$'
            elif 'BZ' in symbol:  # Oil futures
                pip_multiplier = 1
                unit = '$'
            else:
                pip_multiplier = 1
                unit = 'pts'
            
            if entry_price and stop_loss:
                if direction == "LONG":
                    sl_amount = abs(entry_price - stop_loss) * pip_multiplier
                    tp_amount = abs(take_profit - entry_price) * pip_multiplier if take_profit else sl_amount * rr_ratio if rr_ratio else 0
                else:
                    sl_amount = abs(stop_loss - entry_price) * pip_multiplier
                    tp_amount = abs(entry_price - take_profit) * pip_multiplier if take_profit else sl_amount * rr_ratio if rr_ratio else 0
            else:
                sl_amount = 0
                tp_amount = 0
            
            detail = f"""<b>#{i} {symbol} {direction}</b>
📊 <b>Entry:</b> {entry_price:.5f} | <b>SL:</b> {stop_loss:.5f} | <b>TP:</b> {take_profit:.5f}
📈 <b>RR:</b> 1:{rr_ratio:.1f} | <b>Risk:</b> {sl_amount:.1f} {unit} | <b>Reward:</b> {tp_amount:.1f} {unit}
🎯 <b>Confidence:</b> {confidence:.1f}% | <b>Pattern:</b> {pattern} | <b>TF:</b> {timeframe}
💡 <b>Analysis:</b> {reasoning[:100]}{'...' if len(reasoning) > 100 else ''}"""
            
            signal_details.append(detail)
        
        # Build message with header and footer
        header = f"🎯 <b>DAY TRADING SIGNALS</b> 🎯\n\n📅 <b>Detection Time:</b> {detection_time}\n⏰ <b>Valid for:</b> {validity_text}\n\n"
        footer = f"\n\n<b>🎯 OrderFlowIQ v2.0</b> | <b>🟠 LIVE</b>"
        
        # Check if we need to split the message due to Telegram's 4096 character limit
        full_message = header + "\n\n".join(signal_details) + footer
        
        if len(full_message) <= 4000:  # Leave some buffer
            return full_message
        else:
            # Split into multiple messages if needed (for now return first part)
            # In the future, this could be extended to handle multiple message sending
            max_signals = 3  # Start with 3 signals to ensure we stay under limit
            while max_signals > 0:
                limited_details = signal_details[:max_signals]
                test_message = header + "\n\n".join(limited_details) + footer
                
                if len(test_message) <= 4000:
                    if max_signals < len(signals):
                        test_message += f"\n\n<i>... showing {max_signals} of {len(signals)} signals (character limit)</i>"
                    return test_message
                
                max_signals -= 1
            
            # Fallback if even 1 signal is too long
            return header + "<b>Message too long for display</b>" + footer
    
    def _send_message(self, message: str) -> bool:
        if not self.chat_id:
            return False
        
        return self._send_to_recipient(self.chat_id, message)
    
    def _send_to_recipient(self, chat_id: str, message: str) -> bool:
        try:
            url = f"{self.api_url}/sendMessage"
            payload = {
                'chat_id': chat_id,
                'text': message,
                'parse_mode': 'HTML',
                'disable_web_page_preview': True
            }
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('ok'):
                    logger.info(f"Message sent successfully to {chat_id}")
                    return True
                else:
                    logger.error(f"Telegram API error: {result.get('description')}")
                    return False
            else:
                logger.error(f"HTTP error {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send message to {chat_id}: {e}")
            return False

_scalp_notifier: Optional[TelegramNotifier] = None
_swing_notifier: Optional[TelegramNotifier] = None

def get_notifier(signal_type: str = "SCALP") -> Optional[TelegramNotifier]:
    global _scalp_notifier, _swing_notifier
    
    signal_type = signal_type.upper()
    
    if signal_type == "SCALP":
        if _scalp_notifier is None:
            try:
                config = Settings()
                _scalp_notifier = TelegramNotifier(config, "SCALP")
            except Exception as e:
                logger.error(f"Failed to initialize SCALP notifier: {e}")
        return _scalp_notifier
    elif signal_type == "SWING":
        if _swing_notifier is None:
            try:
                config = Settings()
                _swing_notifier = TelegramNotifier(config, "SWING")
            except Exception as e:
                logger.error(f"Failed to initialize SWING notifier: {e}")
        return _swing_notifier
    else:
        logger.warning(f"Unknown signal type: {signal_type}")
        return None

def send_test_notification(signal_type: str = "SCALP") -> bool:
    notifier = get_notifier(signal_type)
    if notifier:
        return notifier.send_test_notification()
    return False

def send_signal_notification(signal, signal_type: str = None) -> bool:
    if signal_type is None:
        # Auto-detect signal type from signal data
        timeframe = signal.get('timeframe', '').lower()
        if timeframe in ['1m', '5m']:
            signal_type = "SCALP"
        elif timeframe in ['1h', '4h']:
            signal_type = "DAY"
        else:
            signal_type = "SWING"
    
    # All individual signal notifications are disabled - use summary mode only
    if signal_type == "SCALP":
        logger.info("SCALP signals disabled. Only DAY trading signals are active.")
        return False
    elif signal_type == "SWING":
        logger.info("SWING signals disabled. Only DAY trading signals are active.")
        return False
    elif signal_type == "DAY":
        logger.info("DAY individual notifications disabled. DAY signals handled by scheduler summary.")
        return False
    
    return False

def send_scalp_summary(signals) -> bool:
    # SCALP signals disabled - DAY trading focus only
    logger.info("SCALP signals disabled. Only DAY trading signals are active.")
    return False

def send_swing_summary(signals) -> bool:
    # SWING signals disabled - DAY trading focus only  
    logger.info("SWING signals disabled. Only DAY trading signals are active.")
    return False

def reset_notifier(signal_type: str = None):
    global _scalp_notifier, _swing_notifier
    if signal_type is None or signal_type.upper() == "SCALP":
        _scalp_notifier = None
    if signal_type is None or signal_type.upper() == "SWING":
        _swing_notifier = None
