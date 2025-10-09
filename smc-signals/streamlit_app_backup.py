import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import subprocess
import sys
from pathlib import Path

from pathlib import Path

from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager

# Page configuration
st.set_page_config(
    page_title="SMC Signals Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Initialize config and database
config = Settings()
db = DatabaseManager(Path(config.db_path))

# Custom CSS for modal popups and enhanced styling
st.markdown("""
<style>
/* Force full width for entire app */
.main .block-container {
    max-width: 100% !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}

/* Signal type badges */
.scalp-badge {
    background-color: #ff6b6b;
    color: white;
    padding: 4px 8px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: bold;
}

.swing-badge {
    background-color: #4dabf7;
    color: white;
    padding: 4px 8px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: bold;
}

/* Table enhancements */
.signal-table {
    border-radius: 8px;
    border: 1px solid #e0e0e0;
}

/* Button styling */
.details-button {
    background-color: #4CAF50;
    color: white;
    border: none;
    padding: 6px 12px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 12px;
}

.details-button:hover {
    background-color: #45a049;
}

/* FORCE WIDER EXPANDERS - More aggressive approach */
.streamlit-expander {
    width: 100% !important;
    max-width: none !important;
    margin: 0 !important;
}

.streamlit-expanderHeader {
    background-color: #007bff !important;
    color: white !important;
    padding: 15px 25px !important;
    border-radius: 8px 8px 0 0 !important;
    font-weight: bold !important;
    font-size: 18px !important;
    width: 100% !important;
    min-width: 1000px !important;
}

.streamlit-expanderContent {
    padding: 25px !important;
    background-color: #f8f9fa !important;
    border-radius: 0 0 10px 10px !important;
    border: 2px solid #dee2e6 !important;
    border-top: none !important;
    margin: 0 !important;
    width: 100% !important;
    min-width: 1000px !important;
    max-width: none !important;
}

/* Force ALL containers to be wider */
.element-container, 
.stContainer,
.block-container,
div[data-testid="stExpander"] {
    width: 100% !important;
    max-width: none !important;
    min-width: 1000px !important;
}

/* Specific targeting for signal details */
div[data-testid="stExpander"] > div {
    width: 100% !important;
    min-width: 1000px !important;
    max-width: none !important;
}

/* Override any width constraints */
.stMarkdown, .stText {
    max-width: none !important;
    width: 100% !important;
}

/* Force columns to spread wider */
div[data-testid="column"] {
    min-width: 200px !important;
}

/* Make sure text doesn't wrap inappropriately */
.element-container p, .element-container div {
    word-wrap: break-word !important;
    white-space: normal !important;
    max-width: none !important;
}

/* Special class for wide modal content */
.wide-modal {
    width: 100% !important;
    min-width: 1000px !important;
    max-width: none !important;
    margin: 0 !important;
    padding: 0 !important;
}
</style>
""", unsafe_allow_html=True)

# Helper functions for signal details modal
def show_signal_details_modal(signal, signal_id):
    """Display signal details in a wide modal popup"""
    modal_key = f"modal_{signal_id}"
    
    # Force full width with CSS class injection
    st.markdown('<div class="wide-modal">', unsafe_allow_html=True)
    
    # Create the expander with full details
    with st.expander(f"🔍 Signal Details - {signal['Symbol']} {signal['Signal']}", expanded=True):
        
        # Close button at the top right
        col_header1, col_header2, col_header3 = st.columns([6, 2, 1])
        with col_header3:
            if st.button("❌ Close", key=f"close_{signal_id}", help="Close signal details"):
                st.session_state[modal_key] = False
                st.rerun()
        
        # Divider
        st.markdown("---")
        
        # Main signal information in wider layout with more columns
        st.markdown("### 📈 Signal Overview")
        
        # Use 6 columns for wider spread
        col1, col2, col3, col4, col5, col6 = st.columns([2, 2, 2, 2, 2, 2])
        
        with col1:
            signal_type = signal.get('Type', signal.get('signal_type', 'Unknown'))
            if signal_type == 'SCALP':
                st.markdown("🔥 **SCALP Signal**")
                st.caption("Fast scalping opportunity")
            else:
                st.markdown("📈 **SWING Signal**")
                st.caption("Swing trading opportunity")
        
        with col2:
            direction = signal['Signal']
            direction_emoji = "🟢" if direction == 'LONG' else "🔴"
            st.markdown(f"{direction_emoji} **Direction**")
            st.markdown(f"**{direction}**")
        
        with col3:
            st.markdown(f"💱 **Symbol**")
            st.markdown(f"**{signal['Symbol']}**")
        
        with col4:
            st.markdown(f"⏰ **Timeframe**")
            st.markdown(f"**{signal['Timeframe']}**")
        
        with col5:
            pattern = signal.get('Pattern', signal.get('pattern', 'Standard'))
            st.markdown(f"🎯 **Pattern**")
            st.markdown(f"**{pattern}**")
        
        with col6:
            confidence = signal['Confidence']
            if confidence.endswith('%'):
                conf_val = float(confidence.replace('%', ''))
            else:
                conf_val = float(confidence)
            
            conf_emoji = "🔥" if conf_val >= 80 else "⚡" if conf_val >= 60 else "⚠️"
            st.markdown(f"{conf_emoji} **Confidence**")
            st.markdown(f"**{confidence}**")
        
        # Trading details section with horizontal layout
        st.markdown("---")
        st.markdown("### 💰 Trading Details")
        
        # Use 5 columns for trading information
        trade_col1, trade_col2, trade_col3, trade_col4, trade_col5 = st.columns([2, 2, 2, 2, 2])
        
        with trade_col1:
            entry_price = signal.get('Entry_Price', 'N/A')
            st.markdown(f"🎯 **Entry Price**")
            st.markdown(f"**{entry_price}**")
        
        with trade_col2:
            sl_pips = signal.get('SL_Pips', signal.get('sl_pips', 'N/A'))
            st.markdown(f"🛡️ **Stop Loss**")
            st.markdown(f"**{sl_pips} pips**")
        
        with trade_col3:
            tp_pips = signal.get('TP_Pips', signal.get('tp_pips', 'N/A'))
            st.markdown(f"🎯 **Take Profit**")
            st.markdown(f"**{tp_pips} pips**")
        
        with trade_col4:
            rr_ratio = "N/A"
            try:
                if sl_pips != 'N/A' and tp_pips != 'N/A':
                    rr_ratio = f"{float(tp_pips) / float(sl_pips):.2f}"
            except:
                pass
            st.markdown(f"⚖️ **R:R Ratio**")
            st.markdown(f"**{rr_ratio}**")
        
        with trade_col5:
            timestamp = signal.get('Timestamp', signal.get('timestamp', 'N/A'))
            if timestamp != 'N/A':
                try:
                    if isinstance(timestamp, str):
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        formatted_time = dt.strftime("%H:%M:%S")
                    else:
                        formatted_time = timestamp.strftime("%H:%M:%S")
                    st.markdown(f"🕐 **Time Generated**")
                    st.markdown(f"**{formatted_time}**")
                except:
                    st.markdown(f"🕐 **Time**")
                    st.markdown(f"**{timestamp}**")
        
        # Additional details section
        st.markdown("---")
        st.markdown("### 📊 Additional Information")
        
        # Use 4 columns for additional info
        info_col1, info_col2, info_col3, info_col4 = st.columns([3, 3, 3, 3])
        
        with info_col1:
            signal_id_display = signal.get('Signal_ID', signal.get('signal_id', 'N/A'))
            st.markdown(f"🆔 **Signal ID**")
            st.markdown(f"`{signal_id_display}`")
        
        with info_col2:
            setup_index = signal.get('Setup_Index', signal.get('setup_index', 'N/A'))
            st.markdown(f"📍 **Setup Index**")
            st.markdown(f"**{setup_index}**")
        
        with info_col3:
            valid_until = signal.get('Valid_Until', signal.get('valid_until', 'N/A'))
            st.markdown(f"⏳ **Valid Until**")
            st.markdown(f"**{valid_until}**")
        
        with info_col4:
            # Calculate potential profit
            try:
                if isinstance(tp_pips, (int, float)) and isinstance(sl_pips, (int, float)):
                    potential = f"+{tp_pips} / -{sl_pips} pips"
                else:
                    potential = "See above"
                st.markdown(f"💵 **Potential**")
                st.markdown(f"**{potential}**")
            except:
                st.markdown(f"💵 **Status**")
                st.markdown(f"**Active**")
    
    # Close the wide modal div
    st.markdown('</div>', unsafe_allow_html=True)
            
            # Price levels section
            st.markdown("### 💰 Price Levels & Risk Management")
            price_col1, price_col2, price_col3 = st.columns([3, 3, 3])
            
            with price_col1:
                st.markdown("#### 📍 Entry")
                st.markdown(f"**Entry Price:** `{signal['Entry']}`")
                if 'entry_reason' in signal and signal['entry_reason']:
                    st.caption(f"Reason: {signal['entry_reason']}")
            
            with price_col2:
                st.markdown("#### 🛑 Stop Loss")
                # Calculate and show actual SL price
                try:
                    entry_price = float(signal['Entry']) if isinstance(signal['Entry'], str) else signal['Entry']
                    sl_pips_str = str(signal.get('SL Pips', '')).strip()
                    
                    if sl_pips_str not in ['-', 'N/A', 'None', ''] and sl_pips_str.lower() != 'nan':
                        sl_pips = float(sl_pips_str)
                        # Calculate actual SL price
                        if 'JPY' in signal['Symbol']:
                            pip_value = 0.01
                        else:
                            pip_value = 0.0001
                        
                        direction = signal['Signal']
                        if direction == 'LONG':
                            sl_price = entry_price - (sl_pips * pip_value)
                        else:
                            sl_price = entry_price + (sl_pips * pip_value)
                        
                        st.markdown(f"**SL Price:** `{sl_price:.4f}`")
                        st.caption(f"Distance: {sl_pips} pips")
                    else:
                        st.markdown(f"**SL Price:** `{signal.get('stop_loss', 'N/A')}`")
                        
                except (ValueError, TypeError):
                    st.markdown(f"**SL Price:** `{signal.get('stop_loss', 'N/A')}`")
                
                if 'sl_reason' in signal and signal['sl_reason']:
                    st.caption(f"Reason: {signal['sl_reason']}")
            
            with price_col3:
                st.markdown("#### 🎯 Take Profit")
                # Calculate and show actual TP price
                try:
                    tp_pips_str = str(signal.get('TP Pips', '')).strip()
                    
                    if tp_pips_str not in ['-', 'N/A', 'None', ''] and tp_pips_str.lower() != 'nan':
                        tp_pips = float(tp_pips_str)
                        
                        if 'JPY' in signal['Symbol']:
                            pip_value = 0.01
                        else:
                            pip_value = 0.0001
                        
                        direction = signal['Signal']
                        if direction == 'LONG':
                            tp_price = entry_price + (tp_pips * pip_value)
                        else:
                            tp_price = entry_price - (tp_pips * pip_value)
                        
                        st.markdown(f"**TP Price:** `{tp_price:.4f}`")
                        st.caption(f"Distance: {tp_pips} pips")
                    else:
                        st.markdown(f"**TP Price:** `{signal.get('take_profit', 'N/A')}`")
                        
                except (ValueError, TypeError):
                    st.markdown(f"**TP Price:** `{signal.get('take_profit', 'N/A')}`")
                
                if 'tp_reason' in signal and signal['tp_reason']:
                    st.caption(f"Reason: {signal['tp_reason']}")
            
            # Additional metrics
            if any([signal.get('breakeven_win_rate'), signal.get('reward_percentage')]):
                st.markdown("---")
                st.markdown("### 📊 Additional Metrics")
                metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                
                with metric_col1:
                    if 'breakeven_win_rate' in signal and signal['breakeven_win_rate']:
                        st.metric("Breakeven Win Rate", f"{float(signal['breakeven_win_rate']):.1%}")
                
                with metric_col2:
                    if 'reward_percentage' in signal and signal['reward_percentage']:
                        st.metric("Reward %", f"{signal['reward_percentage']:.2f}%")
                
                with metric_col3:
                    # SCALP-specific information
                    if signal.get('Type', '').upper() == 'SCALP':
                        if 'valid_until' in signal and pd.notna(signal['valid_until']):
                            valid_time = pd.to_datetime(signal['valid_until']).strftime('%H:%M')
                            st.metric("Valid Until", valid_time)
                
                with metric_col4:
                    st.metric("Signal Time", signal['Time'])
            
            # Signal reasoning section
            if 'reasoning' in signal and signal['reasoning']:
                st.markdown("---")
                st.markdown("### 💡 Signal Analysis & Reasoning")
                # Display reasoning in a nice info box with proper width
                st.info(signal['reasoning'])
            
            # Pattern details if available
            pattern = signal.get('Pattern', '')
            if pattern and len(pattern) > 0:
                st.markdown("---")
                st.markdown("### 🎯 Pattern Information")
                st.markdown(f"**Detected Pattern:** {pattern}")
                
                # Show timeframe-specific info
                if signal.get('Type', '').upper() == 'SCALP':
                    st.caption("🔄 Short-term scalping pattern detected on 1m/5m timeframes")
                else:
                    st.caption("📈 Medium-term swing pattern detected on 15m timeframes")
            
            st.markdown("---")
        
        st.markdown('</div>', unsafe_allow_html=True)

def create_signal_table_with_details_button(signals_df, table_type):
    """Create a signal table with details buttons in each row"""
    if len(signals_df) == 0:
        st.info(f"No {table_type} signals found")
        return
    
    # Create table header
    col_widths = [0.8, 1.2, 0.8, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    header_cols = st.columns(col_widths)
    
    headers = ['Time', 'Symbol', 'Signal', 'Timeframe', 'Pattern', 'Confidence', 'Entry', 'Stop Loss', 'Take Profit', 'Details']
    
    # Display headers with styling
    for i, header in enumerate(headers):
        with header_cols[i]:
            st.markdown(f"**{header}**")
    
    st.markdown("---")
    
    # Display each signal as a row
    for idx, (_, signal) in enumerate(signals_df.iterrows()):
        cols = st.columns(col_widths)
        
        with cols[0]:  # Time
            st.write(signal['Time'])
        
        with cols[1]:  # Symbol
            badge_color = "#ff6b6b" if table_type == "SCALP" else "#4dabf7"
            st.markdown(f"<span style='background-color: {badge_color}; color: white; padding: 2px 6px; border-radius: 8px; font-size: 12px;'>{signal['Symbol']}</span>", unsafe_allow_html=True)
        
        with cols[2]:  # Signal
            direction_emoji = "🟢" if signal['Signal'] == 'LONG' else "🔴"
            st.write(f"{direction_emoji} {signal['Signal']}")
        
        with cols[3]:  # Timeframe
            st.write(signal['Timeframe'])
        
        with cols[4]:  # Pattern
            pattern_text = signal.get('Pattern', '')
            if pattern_text and len(pattern_text) > 0:
                st.write(pattern_text[:15] + "..." if len(pattern_text) > 15 else pattern_text)
            else:
                st.write("-")
        
        with cols[5]:  # Confidence
            confidence_val = float(signal['Confidence'].replace('%', ''))
            if confidence_val >= 80:
                st.markdown(f"🔥 **{signal['Confidence']}**")
            elif confidence_val >= 70:
                st.markdown(f"⭐ **{signal['Confidence']}**")
            else:
                st.write(signal['Confidence'])
        
        with cols[6]:  # Entry
            st.write(signal['Entry'])
        
        with cols[7]:  # Stop Loss Price
            try:
                # Calculate actual SL price from entry price and pips
                entry_price = float(signal['Entry']) if isinstance(signal['Entry'], str) else signal['Entry']
                
                # Handle various non-numeric values for SL Pips
                sl_pips_str = str(signal['SL Pips']).strip()
                if sl_pips_str in ['-', 'N/A', 'None', ''] or sl_pips_str.lower() == 'nan':
                    st.write("-")
                else:
                    sl_pips = float(sl_pips_str)
                    
                    # Determine pip value based on symbol
                    if 'JPY' in signal['Symbol']:
                        pip_value = 0.01  # For JPY pairs, 1 pip = 0.01
                    else:
                        pip_value = 0.0001  # For other pairs, 1 pip = 0.0001
                    
                    # Calculate SL price
                    if signal['Signal'] == 'LONG':
                        sl_price = entry_price - (sl_pips * pip_value)
                    else:  # SHORT
                        sl_price = entry_price + (sl_pips * pip_value)
                    
                    st.write(f"{sl_price:.4f}")
            except (ValueError, TypeError):
                st.write("-")
        
        with cols[8]:  # Take Profit Price
            try:
                # Calculate actual TP price from entry price and pips
                tp_pips_str = str(signal['TP Pips']).strip()
                if tp_pips_str in ['-', 'N/A', 'None', ''] or tp_pips_str.lower() == 'nan':
                    st.write("-")
                else:
                    tp_pips = float(tp_pips_str)
                    
                    # Use the same pip_value from SL calculation
                    if 'JPY' in signal['Symbol']:
                        pip_value = 0.01
                    else:
                        pip_value = 0.0001
                    
                    # Calculate TP price
                    if signal['Signal'] == 'LONG':
                        tp_price = entry_price + (tp_pips * pip_value)
                    else:  # SHORT
                        tp_price = entry_price - (tp_pips * pip_value)
                    
                    st.write(f"{tp_price:.4f}")
            except (ValueError, TypeError):
                st.write("-")
        
        with cols[9]:  # Details Button
            signal_id = f"{table_type}_{signal['Symbol']}_{signal['Time']}_{idx}"
            if st.button("📊 Details", key=f"btn_{signal_id}", help="View detailed signal information"):
                st.session_state[f"modal_{signal_id}"] = True
            
            # Show modal if button was clicked
            if st.session_state.get(f"modal_{signal_id}", False):
                show_signal_details_modal(signal, signal_id)
        
        # Add a subtle separator
        if idx < len(signals_df) - 1:
            st.markdown("<hr style='margin: 5px 0; border: 0.5px solid #e0e0e0;'>", unsafe_allow_html=True)

# Sidebar navigation
with st.sidebar:
    st.title("📈 SMC Signals")
    
    # Navigation
    if "page" not in st.session_state:
        st.session_state.page = "dashboard"
    
    page = st.radio(
        "Navigate",
        ["Dashboard", "Settings", "Logs"],
        index=["Dashboard", "Settings", "Logs"].index(st.session_state.page.title())
    )
    st.session_state.page = page.lower()
    
    # Auto-start scheduler service on app launch
    if "scheduler_auto_started" not in st.session_state:
        st.session_state.scheduler_auto_started = True
        try:
            # Check if service is already running
            result = subprocess.run([sys.executable, "scheduler_service.py", "status"], 
                                  capture_output=True, text=True, cwd=Path(__file__).parent)
            
            if "stopped" in result.stdout or "not running" in result.stdout.lower():
                # Start the service in background
                subprocess.Popen([sys.executable, "scheduler_service.py", "start"],
                               cwd=Path(__file__).parent,
                               creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0)
                time.sleep(3)  # Give service time to start
        except Exception as e:
            st.error(f"Failed to auto-start scheduler: {e}")
    
    # Scheduler status with control buttons
    st.subheader("📡 Signal Generation Status")
    
    try:
        result = subprocess.run([sys.executable, "scheduler_service.py", "status"], 
                              capture_output=True, text=True, cwd=Path(__file__).parent)
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            if "running" in result.stdout:
                st.success("🟢 **Automated Signal Generation Active**")
                st.info("� **SWING Signals:** Every 15 minutes (0, 15, 30, 45)")
                st.info("⚡ **SCALP Signals:** Every 5 minutes")
            else:
                st.warning("🟡 **Signal Generation Service Not Running**")
                st.info("Click the button to start the service")
        
        with col2:
            if "running" not in result.stdout:
                if st.button("🚀 Start Service", key="start_scheduler"):
                    with st.spinner("Starting scheduler service..."):
                        subprocess.Popen([sys.executable, "scheduler_service.py", "start"], 
                                       cwd=Path(__file__).parent,
                                       creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0)
                        time.sleep(3)
                    st.success("Service started!")
                    st.rerun()
            else:
                if st.button("🔄 Restart", key="restart_scheduler"):
                    with st.spinner("Restarting scheduler service..."):
                        subprocess.run([sys.executable, "scheduler_service.py", "stop"], 
                                     cwd=Path(__file__).parent)
                        time.sleep(2)
                        subprocess.Popen([sys.executable, "scheduler_service.py", "start"], 
                                       cwd=Path(__file__).parent,
                                       creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0)
                        time.sleep(3)
                    st.success("Service restarted!")
                    st.rerun()
                    
    except Exception as e:
        st.error(f"Error checking scheduler status: {e}")
        if st.button("🚀 Try Start Service", key="try_start_scheduler"):
            try:
                subprocess.Popen([sys.executable, "scheduler_service.py", "start"], 
                               cwd=Path(__file__).parent,
                               creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0)
                st.success("Service start attempted!")
                time.sleep(3)
                st.rerun()
            except Exception as start_error:
                st.error(f"Failed to start: {start_error}")

# Dashboard Page
if st.session_state.page == "dashboard":
    st.title("📈 SMC Signals Dashboard")
    
    # Auto-refresh (disabled by default to prevent freezing)
    if "auto_refresh" not in st.session_state:
        st.session_state.auto_refresh = False
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.write("**Live Signal Dashboard**")
    
    with col2:
        auto_refresh = st.checkbox("Auto-refresh", value=st.session_state.auto_refresh)
        st.session_state.auto_refresh = auto_refresh
    
    with col3:
        if st.button("🔄 Refresh Now"):
            st.rerun()
    
    # Get min confidence from settings
    settings_file = Path("settings.json")
    min_confidence = 0.6
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                settings = json.load(f)
                min_confidence = settings.get("min_confidence", 0.6)
        except:
            pass
    
    # Display current date and time
    current_time = datetime.now()
    st.info(f"Last updated: {current_time.strftime('%Y-%m-%d %H:%M:%S')} | Min confidence: {min_confidence}")
    
    # Get today's signals
    current_time = datetime.now()
    signals_list = db.get_signals(days_back=1)  # Get last 1 day of signals
    signals = pd.DataFrame(signals_list) if signals_list else pd.DataFrame()
    
    if not signals.empty:
        # Filter by confidence
        filtered_signals = signals[signals['confidence'] >= min_confidence]
        
        # Signals tables - separate for SCALP and SWING
        if not filtered_signals.empty:
            # Sort by created_at (most recent first)
            display_signals = filtered_signals.sort_values('created_at', ascending=False).copy()
            
            # Format for display with proper handling of missing fields
            display_signals['Time'] = pd.to_datetime(display_signals['created_at']).dt.strftime('%H:%M')
            display_signals['Symbol'] = display_signals['symbol']
            display_signals['Type'] = display_signals.get('signal_type', 'swing').str.upper()
            display_signals['Signal'] = display_signals['direction'].str.upper()
            display_signals['Pattern'] = display_signals.get('pattern', '').fillna('')
            display_signals['Timeframe'] = display_signals.get('timeframe', '15m').fillna('15m')
            display_signals['Confidence'] = display_signals['confidence'].apply(lambda x: f"{x:.1f}%")
            display_signals['Entry'] = display_signals['entry_price'].apply(lambda x: f"{x:.4f}")
            
            # Handle SL Pips with fallback calculation
            if 'sl_pips' in display_signals.columns and display_signals['sl_pips'].notna().any():
                display_signals['SL Pips'] = display_signals['sl_pips'].apply(
                    lambda x: f"{x:.1f}" if x and x > 0 else "N/A"
                )
            else:
                # Calculate pips manually from entry and stop loss
                display_signals['SL Pips'] = display_signals.apply(
                    lambda row: f"{abs(row['entry_price'] - row['stop_loss']) * 10000:.1f}" 
                    if 'JPY' not in row['symbol'] else f"{abs(row['entry_price'] - row['stop_loss']) * 100:.1f}",
                    axis=1
                )
            
            # Handle TP Pips with fallback calculation
            if 'tp_pips' in display_signals.columns and display_signals['tp_pips'].notna().any():
                display_signals['TP Pips'] = display_signals['tp_pips'].apply(
                    lambda x: f"{x:.1f}" if x and x > 0 else "N/A"
                )
            else:
                # Calculate pips manually from entry and take profit
                display_signals['TP Pips'] = display_signals.apply(
                    lambda row: f"{abs(row['take_profit'] - row['entry_price']) * 10000:.1f}" 
                    if 'JPY' not in row['symbol'] else f"{abs(row['take_profit'] - row['entry_price']) * 100:.1f}",
                    axis=1
                )
            
            display_signals['R:R'] = display_signals['risk_reward'].apply(lambda x: f"1:{x:.1f}")
            
            # Handle Risk % with fallback
            if 'risk_percentage' in display_signals.columns and display_signals['risk_percentage'].notna().any():
                display_signals['Risk %'] = display_signals['risk_percentage'].apply(
                    lambda x: f"{x:.2f}%" if x and x > 0 else "N/A"
                )
            else:
                # Calculate risk percentage manually
                display_signals['Risk %'] = display_signals.apply(
                    lambda row: f"{(abs(row['entry_price'] - row['stop_loss']) / row['entry_price'] * 100):.2f}%",
                    axis=1
                )
            
            # Separate signals by type
            scalp_signals = display_signals[display_signals['Type'] == 'SCALP']
            swing_signals = display_signals[display_signals['Type'] == 'SWING']
            
            # Create tabs for different signal types
            tab1, tab2 = st.tabs(["⚡ SCALP Signals", "📈 SWING Signals"])
            
            with tab1:
                st.markdown("### ⚡ SCALP Signals (1m/5m Timeframes)")
                
                # SCALP-specific metrics
                scalp_filtered = scalp_signals[scalp_signals['confidence'] >= min_confidence] if not scalp_signals.empty else pd.DataFrame()
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total SCALP Signals Today", len(scalp_signals))
                with col2:
                    st.metric("High Confidence SCALP", len(scalp_filtered))
                with col3:
                    avg_conf = f"{scalp_filtered['confidence'].mean():.1f}%" if not scalp_filtered.empty else "N/A"
                    st.metric("Avg SCALP Confidence", avg_conf)
                with col4:
                    # Calculate next SCALP run (every 5 minutes)
                    current_minute = current_time.minute
                    next_scalp_minute = ((current_minute // 5) + 1) * 5
                    if next_scalp_minute >= 60:
                        next_scalp_minute = 0
                        next_scalp_hour = current_time.hour + 1
                        if next_scalp_hour == 24:
                            next_scalp_hour = 0
                    else:
                        next_scalp_hour = current_time.hour
                    
                    next_scalp_run = current_time.replace(hour=next_scalp_hour, minute=next_scalp_minute, second=0, microsecond=0)
                    if next_scalp_hour == 0 and current_time.hour == 23:
                        next_scalp_run = next_scalp_run + timedelta(days=1)
                    
                    minutes_to_next_scalp = int((next_scalp_run - current_time).total_seconds() / 60)
                    st.metric("Next SCALP Run", f"{minutes_to_next_scalp} min")
                
                st.markdown("---")
                
                if not scalp_signals.empty:
                    st.info(f"🔥 **{len(scalp_signals)} SCALP signals** detected today with short-term patterns")
                    create_signal_table_with_details_button(scalp_signals, "SCALP")
                else:
                    st.info("No SCALP signals found today. SCALP signals are generated every 5 minutes.")
            
            with tab2:
                st.markdown("### 📈 SWING Signals (15m Timeframes)")
                
                # SWING-specific metrics
                swing_filtered = swing_signals[swing_signals['confidence'] >= min_confidence] if not swing_signals.empty else pd.DataFrame()
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total SWING Signals Today", len(swing_signals))
                with col2:
                    st.metric("High Confidence SWING", len(swing_filtered))
                with col3:
                    avg_conf = f"{swing_filtered['confidence'].mean():.1f}%" if not swing_filtered.empty else "N/A"
                    st.metric("Avg SWING Confidence", avg_conf)
                with col4:
                    # Calculate next SWING run (0, 15, 30, 45 minutes)
                    current_minute = current_time.minute
                    if current_minute < 15:
                        next_swing_minute = 15
                        next_swing_hour = current_time.hour
                    elif current_minute < 30:
                        next_swing_minute = 30
                        next_swing_hour = current_time.hour
                    elif current_minute < 45:
                        next_swing_minute = 45
                        next_swing_hour = current_time.hour
                    else:  # current_minute >= 45
                        next_swing_minute = 0
                        next_swing_hour = current_time.hour + 1
                        if next_swing_hour == 24:
                            next_swing_hour = 0
                    
                    next_swing_run = current_time.replace(hour=next_swing_hour, minute=next_swing_minute, second=0, microsecond=0)
                    if next_swing_hour == 0 and current_time.hour == 23:
                        next_swing_run = next_swing_run + timedelta(days=1)
                    
                    minutes_to_next_swing = int((next_swing_run - current_time).total_seconds() / 60)
                    st.metric("Next SWING Run", f"{minutes_to_next_swing} min")
                
                st.markdown("---")
                
                if not swing_signals.empty:
                    st.info(f"🎯 **{len(swing_signals)} SWING signals** detected today with medium-term patterns")
                    create_signal_table_with_details_button(swing_signals, "SWING")
                else:
                    st.info("No SWING signals found today. SWING signals are generated every 15 minutes.")
            
            # Enhanced Charts Section
            st.markdown("---")
            st.subheader("📊 Signal Analytics")
            
            if len(display_signals) > 1:
                chart_col1, chart_col2, chart_col3 = st.columns(3)
                
                with chart_col1:
                    # Signal type distribution (SCALP vs SWING)
                    type_counts = display_signals['Type'].value_counts()
                    fig_type = px.pie(
                        values=type_counts.values,
                        names=type_counts.index,
                        title="📈 Signal Type Distribution",
                        color_discrete_map={'SCALP': '#ff6b6b', 'SWING': '#4dabf7'}
                    )
                    st.plotly_chart(fig_type, use_container_width=True)
                
                with chart_col2:
                    # Direction distribution (LONG vs SHORT)
                    direction_counts = display_signals['Signal'].value_counts()
                    fig_direction = px.pie(
                        values=direction_counts.values,
                        names=direction_counts.index,
                        title="🔄 Direction Distribution",
                        color_discrete_map={'LONG': '#51cf66', 'SHORT': '#ff8cc8'}
                    )
                    st.plotly_chart(fig_direction, use_container_width=True)
                
                with chart_col3:
                    # Confidence distribution by timeframe
                    fig_conf = px.box(
                        display_signals,
                        x='Timeframe',
                        y='confidence',
                        title="📊 Confidence by Timeframe",
                        color='Type',
                        color_discrete_map={'SCALP': '#ff6b6b', 'SWING': '#4dabf7'}
                    )
                    fig_conf.update_yaxes(tickformat='.1f')
                    st.plotly_chart(fig_conf, use_container_width=True)
                
                # Timeline chart
                st.markdown("### ⏰ Signal Timeline")
                fig_timeline = px.scatter(
                    display_signals.sort_values('created_at'),
                    x='Time',
                    y='Symbol',
                    color='Type',
                    size='confidence',
                    hover_data=['Signal', 'Confidence', 'Pattern'],
                    title="Signal Timeline (Size = Confidence)",
                    color_discrete_map={'SCALP': '#ff6b6b', 'SWING': '#4dabf7'}
                )
                fig_timeline.update_layout(height=400)
                st.plotly_chart(fig_timeline, use_container_width=True)
        else:
            st.info(f"No signals today with confidence >= {min_confidence:.1%}")
    else:
        st.info("No signals generated today")
        
        # Show placeholder metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Signals Today", 0)
        with col2:
            st.metric("High Confidence", 0)
        with col3:
            st.metric("Success Rate", "N/A")
        with col4:
            # Calculate next run time (0, 15, 30, 45 minutes)
            current_minute = current_time.minute
            if current_minute < 15:
                next_minute = 15
                next_hour = current_time.hour
            elif current_minute < 30:
                next_minute = 30
                next_hour = current_time.hour
            elif current_minute < 45:
                next_minute = 45
                next_hour = current_time.hour
            else:  # current_minute >= 45
                next_minute = 0
                next_hour = current_time.hour + 1
                if next_hour == 24:
                    next_hour = 0
            
            next_run = current_time.replace(hour=next_hour, minute=next_minute, second=0, microsecond=0)
            if next_hour == 0 and current_time.hour == 23:  # Handle day rollover
                next_run = next_run + timedelta(days=1)
            
            minutes_to_next = int((next_run - current_time).total_seconds() / 60)
            st.metric("Next Run", f"{minutes_to_next} min")
    
    # Auto-refresh functionality
    if auto_refresh:
        # Use st.empty to create a countdown timer
        time.sleep(2)  # Small delay to avoid rapid refresh loops
        st.rerun()

# Settings Page
elif st.session_state.page == "settings":
    st.title("⚙️ Settings")
    
    # Load current settings
    settings_file = Path("settings.json")
    current_settings = {"min_confidence": 0.6}
    
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                current_settings = json.load(f)
        except:
            pass
    
    st.subheader("Signal Filtering")
    
    # Min confidence setting
    min_confidence = st.slider(
        "Minimum Confidence Threshold (%)",
        min_value=0.0,
        max_value=100.0,
        value=current_settings.get("min_confidence", 65.0),
        step=1.0,
        help="Only show signals with confidence above this threshold (applies to both SWING and SCALP)"
    )
    
    st.subheader("Pipeline Settings")
    
    # SCALP enable/disable
    scalp_enabled = st.checkbox(
        "Enable SCALP Signal Detection",
        value=current_settings.get("scalp_enabled", True),
        help="Enable detection of scalping signals on 1m/5m timeframes"
    )
    
    if scalp_enabled:
        st.info("✅ SCALP signals will be generated every 5 minutes")
        st.write("**SCALP Pipeline Features:**")
        st.write("• 1-minute and 5-minute chart analysis")
        st.write("• Fast scalping patterns (15-30 minute trades)")
        st.write("• Automatic expiry times")
        st.write("• Pattern-based setups")
    else:
        st.warning("⚠️ SCALP signal detection is disabled")
    
    st.info("**SWING Pipeline:** Always enabled, runs every 15 minutes (0, 15, 30, 45)")
    
    # Save settings
    col1, col2 = st.columns([1, 1])
    
    with col1:
        if st.button("Save Settings"):
            new_settings = {
                "min_confidence": min_confidence,
                "scalp_enabled": scalp_enabled
            }
            
            try:
                with open(settings_file, 'w') as f:
                    json.dump(new_settings, f, indent=2)
                st.success("Settings saved successfully!")
            except Exception as e:
                st.error(f"Error saving settings: {e}")
    
    with col2:
        if st.button("🧪 Test Telegram", help="Send a test notification to verify Telegram integration"):
            if config.telegram_enabled:
                try:
                    from smc_signals.notifications.telegram import TelegramNotifier
                    notifier = TelegramNotifier(
                        config.telegram_bot_token,
                        config.telegram_recipients
                    )
                    
                    test_message = f"""
🧪 **TEST NOTIFICATION**

**OrderFlowIQ - SMC Signals Dashboard**
📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
✅ Status: Telegram integration working!
🎯 Chat ID: {config.telegram_recipients}

*This is a test message to verify your Telegram notifications are properly configured.*

#OrderFlowIQ #SMCSignals #Test
                    """.strip()
                    
                    results = notifier.send_message(test_message)
                    if any(results.values()):
                        successful_recipients = [recipient for recipient, success in results.items() if success]
                        st.success(f"✅ Test notification sent successfully to {len(successful_recipients)} recipient(s)!")
                        st.info(f"📱 Sent to: {', '.join(successful_recipients)}")
                    else:
                        st.error("❌ Failed to send test notification to any recipients")
                    
                except Exception as e:
                    st.error(f"❌ Telegram test failed: {e}")
            else:
                st.warning("❌ Telegram is not enabled. Please configure TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env file.")
    
    # Display current configuration
    st.subheader("Current Configuration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Data Settings**")
        st.write(f"• Lookback Days: {config.data_lookback_days}")
        st.write(f"• Symbols: {', '.join(config.symbols)}")
        st.write(f"• Timeframe: {config.timeframe}")
    
    with col2:
        st.write("**Model Settings**")
        st.write(f"• Min Confidence: {min_confidence:.1%}")
        st.write(f"• Database: {config.db_path}")
        if config.telegram_enabled:
            st.write("• Telegram: ✅ Enabled")
            if config.telegram_recipients:
                st.write(f"• Chat ID: {config.telegram_recipients}")
        else:
            st.write("• Telegram: ❌ Disabled")
            st.write("• Configure in .env file to enable notifications")

# Logs Page
elif st.session_state.page == "logs":
    st.title("📋 Execution Logs")
    
    # Load run logs
    run_logs_file = Path("run_logs.json")
    
    if run_logs_file.exists():
        try:
            with open(run_logs_file, 'r') as f:
                logs = json.load(f)
            
            if logs:
                # Convert to DataFrame
                df_logs = pd.DataFrame(logs)
                df_logs['timestamp'] = pd.to_datetime(df_logs['timestamp'])
                df_logs = df_logs.sort_values('timestamp', ascending=False)
                
                # Display summary
                st.subheader("Recent Execution Summary")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Runs", len(df_logs))
                
                with col2:
                    successful_runs = df_logs['status'].eq('success').sum()
                    st.metric("Successful Runs", successful_runs)
                
                with col3:
                    if not df_logs.empty:
                        last_run = df_logs.iloc[0]['timestamp']
                        time_ago = (datetime.now() - last_run).total_seconds() / 60
                        st.metric("Last Run", f"{int(time_ago)} min ago")
                    else:
                        st.metric("Last Run", "Never")
                
                with col4:
                    total_signals = df_logs['signals_generated'].sum()
                    st.metric("Total Signals", int(total_signals))
                
                # Display detailed logs
                st.subheader("Execution History")
                
                # Format for display
                display_logs = df_logs.copy()
                display_logs['Time'] = display_logs['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
                display_logs['Status'] = display_logs['status'].apply(
                    lambda x: "✅ Success" if x == "success" else "❌ Error"
                )
                display_logs['Duration'] = display_logs['duration'].apply(
                    lambda x: f"{x:.1f}s" if pd.notna(x) else "N/A"
                )
                display_logs['Signals'] = display_logs['signals_generated'].astype(int)
                
                st.dataframe(
                    display_logs[['Time', 'Status', 'Duration', 'Signals', 'message']],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "message": st.column_config.TextColumn("Message", width="large")
                    }
                )
                
                # Charts
                if len(df_logs) > 1:
                    st.subheader("Performance Charts")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Signals over time
                        fig_signals = px.line(
                            df_logs.sort_values('timestamp'),
                            x='timestamp',
                            y='signals_generated',
                            title="Signals Generated Over Time",
                            markers=True
                        )
                        st.plotly_chart(fig_signals, use_container_width=True)
                    
                    with col2:
                        # Execution duration
                        fig_duration = px.bar(
                            df_logs.sort_values('timestamp').tail(20),
                            x='timestamp',
                            y='duration',
                            title="Execution Duration (Last 20 runs)",
                        )
                        st.plotly_chart(fig_duration, use_container_width=True)
                
            else:
                st.info("No execution logs available")
                
        except Exception as e:
            st.error(f"Error loading logs: {e}")
    else:
        st.info("No execution logs found")
    
    # Clear logs button
    if st.button("Clear Logs", type="secondary"):
        if run_logs_file.exists():
            run_logs_file.unlink()
            st.success("Logs cleared!")
            st.rerun()