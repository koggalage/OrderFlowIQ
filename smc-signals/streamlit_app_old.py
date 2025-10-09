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

.day-badge {
    background-color: #ff8c00;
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

/* Button styling - specifically for details buttons only */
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

/* Control button sizes - prevent oversized buttons */
div[data-testid="stButton"] > button {
    height: 38px !important;
    min-height: 38px !important;
    max-height: 38px !important;
    font-size: 14px !important;
    padding: 0.25rem 0.75rem !important;
    white-space: nowrap !important;
}

/* RESPONSIVE MODAL EXPANDERS - Enhanced for better formatting */
.streamlit-expander {
    width: 100% !important;
    max-width: 100vw !important;
    margin: 0 auto !important;
    box-sizing: border-box !important;
    border-radius: 12px !important;
    overflow: hidden !important;
}

.streamlit-expanderHeader {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white !important;
    padding: 20px 25px !important;
    border-radius: 12px 12px 0 0 !important;
    font-weight: bold !important;
    font-size: 18px !important;
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    border: none !important;
}

.streamlit-expanderContent {
    padding: 0 !important;
    background-color: transparent !important;
    border-radius: 0 0 12px 12px !important;
    border: none !important;
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    overflow-x: auto !important;
}

/* Responsive expander containers */
div[data-testid="stExpander"] {
    width: 100% !important;
    max-width: 100% !important;
    margin: 15px auto !important;
    box-sizing: border-box !important;
    border-radius: 12px !important;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1) !important;
}

div[data-testid="stExpander"] > div {
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
}

/* Enhanced signal detail grid responsiveness */
@media (max-width: 768px) {
    .signal-details-grid {
        grid-template-columns: 1fr !important;
        gap: 15px !important;
    }
}

/* Checkbox and button container improvements */
div[data-testid="column"] {
    min-width: fit-content !important;
}

/* Prevent text wrapping in signal details */
.element-container p, .element-container div {
    word-wrap: break-word !important;
    white-space: normal !important;
}

/* Wide modal content class */
.wide-modal {
    width: 100% !important;
    min-width: 1000px !important;
    max-width: none !important;
    margin: 0 !important;
    padding: 0 !important;
}
}
</style>
""", unsafe_allow_html=True)

# Helper functions for signal details modal - OPTIMIZED FOR SPEED
@st.cache_data(ttl=300, show_spinner=False)  # Cache for 5 minutes
def _format_signal_details_html(signal, signal_id):
    """Pre-format signal details as HTML for faster rendering"""
    # Extract and format key data
    signal_type = signal.get('Type', signal.get('signal_type', 'Unknown'))
    direction = signal['Signal']
    symbol = signal['Symbol']
    timeframe = signal['Timeframe']
    pattern = signal.get('Pattern', signal.get('pattern', 'Standard'))
    confidence = signal['Confidence']
    
    # Calculate confidence value and emoji
    if confidence.endswith('%'):
        conf_val = float(confidence.replace('%', ''))
    else:
        conf_val = float(confidence)
    conf_emoji = "🔥" if conf_val >= 80 else "⚡" if conf_val >= 60 else "⚠️"
    
    # Get trading details
    entry_price = signal.get('Entry_Price', 'N/A')
    sl_pips = signal.get('SL_Pips', signal.get('sl_pips', 'N/A'))
    tp_pips = signal.get('TP_Pips', signal.get('tp_pips', 'N/A'))
    
    # Calculate R:R ratio
    rr_ratio = "N/A"
    try:
        if sl_pips != 'N/A' and tp_pips != 'N/A':
            rr_ratio = f"{float(tp_pips) / float(sl_pips):.2f}"
    except:
        pass
    
    # Format timestamp
    timestamp = signal.get('Timestamp', signal.get('timestamp', 'N/A'))
    formatted_time = "N/A"
    if timestamp != 'N/A':
        try:
            if isinstance(timestamp, str):
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                formatted_time = dt.strftime("%H:%M:%S")
            else:
                formatted_time = timestamp.strftime("%H:%M:%S")
        except:
            formatted_time = str(timestamp)
    
    # Additional info
    signal_id_display = signal.get('Signal_ID', signal.get('signal_id', 'N/A'))
    setup_index = signal.get('Setup_Index', signal.get('setup_index', 'N/A'))
    valid_until = signal.get('Valid_Until', signal.get('valid_until', 'N/A'))
    
    # Pre-format as single HTML string for faster rendering
    direction_emoji = "🟢" if direction == 'LONG' else "🔴"
    type_info = "🔥 **SCALP Signal**" if signal_type == 'SCALP' else "� **SWING Signal**"
    
    html_content = f"""
    <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #ffffff; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin: 10px 0;">
        
        <!-- Header Section -->
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 12px 12px 0 0; text-align: center;">
            <h2 style="margin: 0; font-size: 24px; font-weight: 700;">{direction_emoji} {symbol} {direction}</h2>
            <div style="margin-top: 10px;">
                <span style="background: rgba(255,255,255,0.2); color: white; padding: 8px 16px; border-radius: 20px; font-weight: bold; font-size: 14px;">
                    {'🎯 DAY' if timeframe in ['4H', '1H'] else '📈 SWING' if timeframe == '15M' else '⚡ SCALP'} TRADING
                </span>
            </div>
            <p style="margin: 8px 0 0 0; opacity: 0.9; font-size: 14px;">
                {'Multi-timeframe analysis with 4H context' if timeframe in ['4H', '1H'] else 'Medium-term swing patterns' if timeframe == '15M' else 'Fast scalping opportunities'}
            </p>
        </div>
        
        <!-- Main Signal Info -->
        <div style="padding: 25px; background: #f8f9fa;">
            <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 25px; margin-bottom: 25px;">
                <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05);">
                    <h4 style="margin: 0 0 15px 0; color: #495057; font-size: 16px; border-bottom: 2px solid #e9ecef; padding-bottom: 8px;">📊 Signal Information</h4>
                    <div style="line-height: 1.8;">
                        <div><strong>⏰ Timeframe:</strong> <span style="color: #007bff; font-weight: 600;">{timeframe}</span></div>
                        <div><strong>🎯 Pattern:</strong> <span style="color: #28a745; font-weight: 600;">{pattern}</span></div>
                        <div><strong>{conf_emoji} Confidence:</strong> <span style="color: #dc3545; font-weight: 600;">{confidence}</span></div>
                        <div><strong>🕐 Generated:</strong> <span style="color: #6c757d; font-weight: 600;">{formatted_time}</span></div>
                    </div>
                </div>
                
                <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05);">
                    <h4 style="margin: 0 0 15px 0; color: #495057; font-size: 16px; border-bottom: 2px solid #e9ecef; padding-bottom: 8px;">💰 Trading Setup</h4>
                    <div style="line-height: 1.8;">
                        <div><strong>🎯 Entry Price:</strong> <span style="color: #007bff; font-weight: 600;">{entry_price}</span></div>
                        <div><strong>🛡️ Stop Loss:</strong> <span style="color: #dc3545; font-weight: 600;">{sl_pips} {'USD' if symbol in ['GC=F', 'BZ=F'] else 'pips'}</span></div>
                        <div><strong>🎖️ Take Profit:</strong> <span style="color: #28a745; font-weight: 600;">{tp_pips} {'USD' if symbol in ['GC=F', 'BZ=F'] else 'pips'}</span></div>
                        <div><strong>⚖️ Risk:Reward:</strong> <span style="color: #6f42c1; font-weight: 600;">1:{float(tp_pips) / float(sl_pips):.1f if sl_pips != 'N/A' and tp_pips != 'N/A' else 'N/A'}</span></div>
                    </div>
                </div>
            </div>
            
            <!-- Additional Details -->
            <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05);">
                <h4 style="margin: 0 0 15px 0; color: #495057; font-size: 16px; border-bottom: 2px solid #e9ecef; padding-bottom: 8px;">� Additional Details</h4>
                <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; line-height: 1.8;">
                    <div><strong>🆔 Signal ID:</strong> <code style="background: #f1f3f4; padding: 4px 8px; border-radius: 4px; font-family: 'Courier New', monospace;">{signal_id_display}</code></div>
                    <div><strong>📍 Setup Index:</strong> <span style="color: #6c757d; font-weight: 600;">{setup_index}</span></div>
                    <div><strong>⏳ Valid Until:</strong> <span style="color: #fd7e14; font-weight: 600;">{valid_until}</span></div>
                    <div><strong>💫 Status:</strong> <span style="color: #28a745; font-weight: 600; background: #d4edda; padding: 4px 8px; border-radius: 12px;">🟢 Active</span></div>
                </div>
            </div>
        </div>
        
        <!-- Footer with branding -->
        <div style="background: #343a40; color: #adb5bd; padding: 15px 25px; border-radius: 0 0 12px 12px; text-align: center; font-size: 12px;">
            <strong>OrderFlowIQ v2.0</strong> • Professional Trading Signals • <em>Trade with confidence</em>
        </div>
    </div>
    """
    
    return html_content

def show_signal_details_modal(signal, signal_id):
    """Display signal details in an optimized modal popup"""
    modal_key = f"modal_{signal_id}"
    
    # Create the expander with pre-formatted content
    with st.expander(f"🔍 Signal Details - {signal['Symbol']} {signal['Signal']}", expanded=True):
        
        # Close button with better styling
        col1, col2, col3 = st.columns([1, 2, 1])
        with col3:
            if st.button("❌ Close Details", key=f"close_{signal_id}", help="Close signal details", type="secondary"):
                st.session_state[modal_key] = False
                st.rerun()
        
        # Render pre-formatted HTML for much faster loading
        formatted_html = _format_signal_details_html(signal, signal_id)
        st.markdown(formatted_html, unsafe_allow_html=True)



# Helper function for creating signal tables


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
            if table_type == "SCALP":
                badge_color = "#ff6b6b"
            elif table_type == "SWING":
                badge_color = "#4dabf7"
            else:  # DAY
                badge_color = "#ff8c00"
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
        st.session_state.page = "scalp_trading"
    
    page = st.radio(
        "Navigate",
        ["SCALP Trading", "Journal", "Settings", "Logs"],
        index=0 if st.session_state.page == "scalp_trading" else
              1 if st.session_state.page == "journal" else
              2 if st.session_state.page == "settings" else 3
    )
    
    # Map page names to internal keys
    page_mapping = {
        "SCALP Trading": "scalp_trading",
        "Journal": "journal",
        "Settings": "settings",
        "Logs": "logs"
    }
    st.session_state.page = page_mapping.get(page, "scalp_trading")
    
    # Auto-start scalp scheduler service on app launch (disabled for now)
    # Users should manually start scalp scheduler if needed
    if "scalp_scheduler_notice" not in st.session_state:
        st.session_state.scalp_scheduler_notice = True
        st.info("💡 **Note:** Only SCALP trading is active. Use `python scalp_scheduler.py` to start signal generation.")
    
    # SCALP Trading Status
    st.subheader("⚡ SCALP Trading Status")
    
    st.info("🎯 **SCALP TRADING MODE** - Only scalp signals are active")
    st.write("**To start signal generation:** Run `python scalp_scheduler.py` in terminal")
    st.write("**Signal frequency:** Every 15 minutes for real-time scalping opportunities")
    st.write("**Auto-trading:** Enabled for high-confidence SCALP signals")
    st.write("**Journal tracking:** All trades are automatically logged")

# Main content based on selected page
# SCALP Trading Page - Primary Focus
if st.session_state.page == "scalp_trading":
    st.title("⚡ SCALP Trading Dashboard - OrderFlowIQ v2.0")
    
    # Auto-refresh (disabled by default to prevent freezing)
    if "scalp_auto_refresh" not in st.session_state:
        st.session_state.scalp_auto_refresh = False
    
    col1, col2, col3 = st.columns([3, 1, 1])
    
    with col1:
        st.write("**High-Frequency SCALP Trading Signals - 1H Context / 15M Execution**")
    
    with col2:
        scalp_auto_refresh = st.checkbox("🔄 Auto-refresh", value=st.session_state.scalp_auto_refresh)
        st.session_state.scalp_auto_refresh = scalp_auto_refresh
    
    with col3:
        if st.button("🔄 Refresh", help="Refresh dashboard data"):
            st.rerun()
    
    # Get min confidence from settings
    settings_file = Path("settings.json")
    min_confidence = 0.7  # Higher threshold for day trading
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                settings = json.load(f)
                min_confidence = settings.get("min_confidence", 0.7)
        except:
            pass
    
    # Display current date and time with next DAY run info
    current_time = datetime.now()
    current_minute = current_time.minute
    
    # Calculate next DAY run (every 30 minutes: 0, 30)
    if current_minute < 30:
        minutes_to_next_day = 30 - current_minute
        next_day_target = f"{current_time.hour:02d}:30"
    else:
        minutes_to_next_day = 60 - current_minute
        next_hour = (current_time.hour + 1) % 24
        next_day_target = f"{next_hour:02d}:00"
    
    st.info(f"📊 **DAY TRADING MODE** | Last updated: {current_time.strftime('%H:%M:%S')} | Next DAY Run: {minutes_to_next_day} min (at {next_day_target}) | Min confidence: {min_confidence}")
    
    # Get today's DAY signals
    signals_list = db.get_signals(days_back=1)  # Get last 1 day of signals
    day_signals = [s for s in signals_list if s.get('signal_type') == 'DAY'] if signals_list else []
    signals = pd.DataFrame(day_signals) if day_signals else pd.DataFrame()
    
    if not signals.empty:
        # Filter by confidence
        signals = signals[signals['confidence'] >= min_confidence * 100]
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
            
            # Show only DAY signals - Focused trading approach
            day_signals = display_signals[display_signals['Type'] == 'DAY']
            
            # SCALP and SWING signals disabled for DAY trading focus
            scalp_signals = pd.DataFrame()  # Disabled
            swing_signals = pd.DataFrame()  # Disabled
            
            # DAY TRADING - PRIMARY FOCUS
            st.markdown("## 🎯 DAY Trading Signals - Multi-Timeframe Analysis")
            st.markdown("*Professional day trading with 4H context and 1H execution*")
            st.markdown("---")
            
            # DAY-specific metrics
            day_filtered = day_signals[day_signals['confidence'] >= min_confidence] if not day_signals.empty else pd.DataFrame()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total DAY Signals Today", len(day_signals))
            with col2:
                st.metric("High Confidence DAY", len(day_filtered))
            with col3:
                avg_conf = f"{day_filtered['confidence'].mean():.1f}%" if not day_filtered.empty else "N/A"
                st.metric("Avg DAY Confidence", avg_conf)
            with col4:
                # Calculate next DAY run (every 30 minutes at 0 and 30)
                current_minute = current_time.minute
                if current_minute < 30:
                    minutes_to_next_day = 30 - current_minute
                else:
                    minutes_to_next_day = 60 - current_minute
                st.metric("Next DAY Run", f"{minutes_to_next_day} min")
            
            st.markdown("---")
            
            if not day_signals.empty:
                st.info(f"🎯 **{len(day_signals)} DAY signals** detected today with confluence patterns and 30-minute validity")
                create_signal_table_with_details_button(day_signals, "DAY")
            else:
                st.info("No DAY signals found today. DAY signals are generated every 30 minutes with 4H context analysis.")
            
            # Enhanced Charts Section - DAY signals focus
                st.markdown("### 📈 DAY Trading Signals (1H/4H Timeframes)")
                
                # DAY signals filtered for confidence threshold
                day_filtered = day_signals[day_signals['confidence'] >= min_confidence] if not day_signals.empty else pd.DataFrame()
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total DAY Signals Today", len(day_signals))
                with col2:
                    st.metric("High Confidence DAY", len(day_filtered))
                with col3:
                    avg_conf = f"{day_filtered['confidence'].mean():.1f}%" if not day_filtered.empty else "N/A"
                    st.metric("Avg DAY Confidence", avg_conf)
                with col4:
                    # Calculate next DAY run (every 30 minutes at 0 and 30)
                    current_minute = current_time.minute
                    current_hour = current_time.hour
                    
                    if current_minute < 30:
                        next_minute = 30
                        next_hour = current_hour
                    else:
                        next_minute = 0
                        next_hour = current_hour + 1
                        if next_hour == 24:
                            next_hour = 0
                    
                    next_day_run = current_time.replace(hour=next_hour, minute=next_minute, second=0, microsecond=0)
                    if next_hour == 0 and current_hour == 23:
                        next_day_run = next_day_run + timedelta(days=1)
                    
                    minutes_to_next_day = int((next_day_run - current_time).total_seconds() / 60)
                    st.metric("Next DAY Run", f"{minutes_to_next_day} min")
                
                st.markdown("---")
                
                if not day_signals.empty:
                    st.info(f"🎯 **{len(day_signals)} DAY signals** detected today with multi-timeframe patterns")
                    create_signal_table_with_details_button(day_signals, "DAY")
                else:
                    st.info("No DAY signals found today. DAY signals are generated every 30 minutes.")
            
            # Enhanced Charts Section
            st.markdown("---")
            st.subheader("📊 Signal Analytics")
            
            if len(day_signals) > 1:
                chart_col1, chart_col2, chart_col3 = st.columns(3)
                
                with chart_col1:
                    # DAY signals by symbol
                    symbol_counts = day_signals['Symbol'].value_counts()
                    fig_symbols = px.pie(
                        values=symbol_counts.values,
                        names=symbol_counts.index,
                        title="📈 DAY Signals by Symbol",
                        color_discrete_sequence=px.colors.qualitative.Set3
                    )
                    st.plotly_chart(fig_symbols, use_container_width=True)
                
                with chart_col2:
                    # Direction distribution (LONG vs SHORT) for DAY signals
                    direction_counts = day_signals['Signal'].value_counts()
                    fig_direction = px.pie(
                        values=direction_counts.values,
                        names=direction_counts.index,
                        title="🔄 DAY Signal Directions",
                        color_discrete_map={'LONG': '#51cf66', 'SHORT': '#ff8cc8'}
                    )
                    st.plotly_chart(fig_direction, use_container_width=True)
                
                with chart_col3:
                    # DAY signal confidence distribution
                    fig_conf = px.box(
                        day_signals,
                        y='confidence',
                        title="📊 DAY Signal Confidence",
                        color_discrete_sequence=['#ff8c00']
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
    if st.session_state.scalp_auto_refresh:
        # Use st.empty to create a countdown timer
        time.sleep(2)  # Small delay to avoid rapid refresh loops
        st.rerun()

# SCALP Trading Page
elif st.session_state.page == "scalp_trading":
    st.title("⚡ SCALP Trading Dashboard - OrderFlowIQ v2.0")
    
    # Auto-refresh (disabled by default to prevent freezing)
    if "scalp_auto_refresh" not in st.session_state:
        st.session_state.scalp_auto_refresh = False
    
    col1, col2, col3 = st.columns([3, 1, 1])
    
    with col1:
        st.write("**High-Frequency SCALP Trading Signals - 1H Context / 15M Execution**")
    
    with col2:
        scalp_auto_refresh = st.checkbox("🔄 Auto-refresh", value=st.session_state.scalp_auto_refresh, key="scalp_refresh")
        st.session_state.scalp_auto_refresh = scalp_auto_refresh
    
    with col3:
        if st.button("🔄 Refresh", help="Refresh scalp data", key="scalp_refresh_btn"):
            st.rerun()
    
    # Get min confidence from settings for scalping
    settings_file = Path("settings.json")
    min_confidence = 0.65  # Lower threshold for scalping
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                settings = json.load(f)
                min_confidence = settings.get("scalp_min_confidence", 0.65)
        except:
            pass
    
    # Display current date and time with next SCALP run info
    current_time = datetime.now()
    current_minute = current_time.minute
    
    # Calculate next SCALP run (every 15 minutes: 0, 15, 30, 45)
    next_scalp_intervals = [0, 15, 30, 45, 60]  # Include 60 to handle rollover
    next_scalp_minute = next(interval for interval in next_scalp_intervals if interval > current_minute)
    
    if next_scalp_minute == 60:
        minutes_to_next_scalp = 60 - current_minute
        next_hour = (current_time.hour + 1) % 24
        next_scalp_target = f"{next_hour:02d}:00"
    else:
        minutes_to_next_scalp = next_scalp_minute - current_minute
        next_scalp_target = f"{current_time.hour:02d}:{next_scalp_minute:02d}"
    
    st.info(f"⚡ **SCALP TRADING MODE** | Last updated: {current_time.strftime('%H:%M:%S')} | Next SCALP Run: {minutes_to_next_scalp} min (at {next_scalp_target}) | Min confidence: {min_confidence}")
    
    # Get today's SCALP signals
    signals_list = db.get_signals(days_back=1)  # Get last 1 day of signals
    scalp_signals = [s for s in signals_list if s.get('signal_type') == 'SCALP'] if signals_list else []
    signals = pd.DataFrame(scalp_signals) if scalp_signals else pd.DataFrame()
    
    if not signals.empty:
        # Filter by confidence
        signals = signals[signals['confidence'] >= min_confidence * 100]
        
        if not signals.empty:
            # Sort by created_at (most recent first)
            display_signals = signals.sort_values('created_at', ascending=False).copy()
            
            # Format for display
            display_signals['Time'] = pd.to_datetime(display_signals['created_at']).dt.strftime('%H:%M')
            display_signals['Symbol'] = display_signals['symbol']
            display_signals['Signal'] = display_signals['direction'].str.upper()
            display_signals['Pattern'] = display_signals.get('pattern', '').fillna('')
            display_signals['Timeframe'] = '15M'  # SCALP uses 15min execution
            display_signals['Confidence'] = display_signals['confidence'].apply(lambda x: f"{x:.1f}%")
            display_signals['Entry'] = display_signals['entry_price'].apply(lambda x: f"{x:.4f}")
            
            # Calculate pips for SCALP
            display_signals['SL Pips'] = display_signals.apply(
                lambda row: f"{abs(row['entry_price'] - row['stop_loss']) * 10000:.1f}" 
                if 'JPY' not in row['symbol'] else f"{abs(row['entry_price'] - row['stop_loss']) * 100:.1f}",
                axis=1
            )
            
            display_signals['TP Pips'] = display_signals.apply(
                lambda row: f"{abs(row['take_profit'] - row['entry_price']) * 10000:.1f}" 
                if 'JPY' not in row['symbol'] else f"{abs(row['take_profit'] - row['entry_price']) * 100:.1f}",
                axis=1
            )
            
            display_signals['R:R'] = display_signals['risk_reward'].apply(lambda x: f"1:{x:.1f}")
            
            display_signals['Risk %'] = display_signals.apply(
                lambda row: f"{(abs(row['entry_price'] - row['stop_loss']) / row['entry_price'] * 100):.2f}%",
                axis=1
            )
            
            # Show SCALP signals table
            st.subheader(f"⚡ SCALP Signals ({len(display_signals)} active)")
            
            # Display columns for SCALP
            columns_to_show = ['Time', 'Symbol', 'Signal', 'Pattern', 'Confidence', 'Entry', 'SL Pips', 'TP Pips', 'R:R', 'Risk %']
            
            # Use the existing signal display function but with SCALP styling
            for idx, row in display_signals.iterrows():
                # Create expandable signal card for SCALP
                with st.expander(f"⚡ {row['Symbol']} - {row['Signal']} - {row['Confidence']} ({row['Time']})", expanded=False):
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.markdown(f"**📊 Signal Details**")
                        st.write(f"• **Pattern:** {row['Pattern']}")
                        st.write(f"• **Timeframe:** 1H/15M Analysis")
                        st.write(f"• **Session:** {signals.iloc[idx].get('session', 'Unknown')}")
                        st.write(f"• **Setup Strength:** {signals.iloc[idx].get('confidence', 0):.1f}%")
                    
                    with col2:
                        st.markdown(f"**💰 Entry & Risk**")
                        st.write(f"• **Entry:** {row['Entry']}")
                        st.write(f"• **Stop Loss:** {signals.iloc[idx]['stop_loss']:.4f}")
                        st.write(f"• **Take Profit:** {signals.iloc[idx]['take_profit']:.4f}")
                        st.write(f"• **Risk:** {row['Risk %']} ({row['SL Pips']} pips)")
                    
                    with col3:
                        st.markdown(f"**🎯 Targets & Analysis**")
                        st.write(f"• **Primary TP:** {row['TP Pips']} pips")
                        
                        # Show 2R and 3R targets if available
                        if 'take_profit_2r' in signals.columns and pd.notna(signals.iloc[idx].get('take_profit_2r')):
                            tp_2r = signals.iloc[idx]['take_profit_2r']
                            st.write(f"• **2R Target:** {tp_2r:.4f}")
                        
                        if 'take_profit_3r' in signals.columns and pd.notna(signals.iloc[idx].get('take_profit_3r')):
                            tp_3r = signals.iloc[idx]['take_profit_3r']
                            st.write(f"• **3R Target:** {tp_3r:.4f}")
                        
                        st.write(f"• **Risk:Reward:** {row['R:R']}")
                        st.write(f"• **Context:** 1H Trend Analysis")
        
        else:
            st.info("No SCALP signals found above confidence threshold.")
    
    else:
        st.info("No SCALP signals generated today. SCALP generation runs every 15 minutes.")
    
    # Auto-refresh functionality for SCALP
    if scalp_auto_refresh:
        time.sleep(2)
        st.rerun()

# Journal Page
elif st.session_state.page == "journal":
    st.title("📝 Trading Journal - OANDA Auto-Placed Trades")
    
    # Import journal manager
    try:
        from smc_signals.journal.journal_manager import get_journal_manager
        journal_manager = get_journal_manager()
        
        # Date filter
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            # Get available dates
            available_dates = journal_manager.get_available_dates()
            
            if available_dates:
                # Default to today
                today = datetime.now().strftime('%Y-%m-%d')
                default_date = today if today in available_dates else available_dates[0]
                
                selected_date = st.selectbox(
                    "Select Date:",
                    options=["Current Date"] + available_dates,
                    index=0 if today in available_dates else 1
                )
                
                if selected_date == "Current Date":
                    selected_date = today
            else:
                selected_date = datetime.now().strftime('%Y-%m-%d')
                st.info("No journal entries found")
        
        with col2:
            if st.button("🔄 Refresh Journal"):
                st.rerun()
        
        with col3:
            if st.button("🔄 Sync Trades"):
                with st.spinner("Syncing with OANDA..."):
                    synced_count = journal_manager.sync_all_open_trades()
                    if synced_count > 0:
                        st.success(f"✅ {synced_count} trades updated")
                    else:
                        st.info("No updates needed")
                    time.sleep(1)
                    st.rerun()
        
        # Get journal entries for selected date
        if selected_date == datetime.now().strftime('%Y-%m-%d'):
            entries = journal_manager.get_journal_entries()  # All recent entries
        else:
            entries = journal_manager.get_journal_entries(date=selected_date)
        
        # Get summary statistics
        summary = journal_manager.get_journal_summary(date=selected_date if selected_date != datetime.now().strftime('%Y-%m-%d') else None)
        
        # Display summary metrics
        if summary:
            st.subheader("📊 Summary Statistics")
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric("Total Trades", summary.get('total_trades', 0))
            
            with col2:
                st.metric("Open Trades", summary.get('open_trades', 0))
            
            with col3:
                wins = summary.get('wins', 0)
                losses = summary.get('losses', 0)
                win_rate = summary.get('win_rate', 0)
                st.metric("Win Rate", f"{win_rate:.1f}%", f"{wins}W / {losses}L")
            
            with col4:
                total_pnl = summary.get('total_pnl_usd', 0)
                st.metric("Total P&L", f"${total_pnl:,.2f}")
            
            with col5:
                avg_r = summary.get('avg_r', 0)
                total_r = summary.get('total_r', 0)
                st.metric("Avg R Multiple", f"{avg_r:.2f}R", f"Total: {total_r:.2f}R")
        
        # Display journal entries
        if entries:
            st.subheader(f"📋 Journal Entries - {selected_date}")
            
            # Create DataFrame for display
            df_data = []
            for entry in entries:
                # Format entry time
                entry_time = entry['entry_time']
                if isinstance(entry_time, str):
                    entry_time = datetime.fromisoformat(entry_time.replace('Z', '+00:00'))
                
                # Calculate duration if closed
                duration = ""
                if entry['exit_time']:
                    exit_time = entry['exit_time']
                    if isinstance(exit_time, str):
                        exit_time = datetime.fromisoformat(exit_time.replace('Z', '+00:00'))
                    duration_delta = exit_time - entry_time
                    duration = f"{duration_delta.total_seconds() / 3600:.1f}h"
                
                # Status color
                status_display = entry['status']
                if status_display == 'WIN':
                    status_display = "🟢 WIN"
                elif status_display == 'LOSS':
                    status_display = "🔴 LOSS"
                else:
                    status_display = "🟡 OPEN"
                
                df_data.append({
                    'Time': entry_time.strftime('%H:%M:%S'),
                    'Trade ID': entry['trade_id'][:8] + '...' if len(entry['trade_id']) > 8 else entry['trade_id'],
                    'Symbol': entry['symbol'],
                    'Side': entry['side'],
                    'Units': f"{entry['units']:,}",
                    'Entry': f"{entry['entry_price']:.5f}",
                    'SL': f"{entry['sl_price']:.5f}",
                    'TP': f"{entry['tp_price']:.5f}",
                    'Risk': f"{entry['risk_pct']:.1f}%",
                    'Risk $': f"${entry['risk_amount_usd']:.2f}",
                    'Status': status_display,
                    'Exit': f"{entry['exit_price']:.5f}" if entry['exit_price'] else "-",
                    'P&L': f"${entry['realized_pnl_usd']:.2f}" if entry['realized_pnl_usd'] else "-",
                    'R Multiple': f"{entry['realized_r']:.2f}R" if entry['realized_r'] else "-",
                    'Duration': duration,
                    'Reason': entry['reason'][:30] + '...' if entry['reason'] and len(entry['reason']) > 30 else (entry['reason'] or '')
                })
            
            # Display table
            df = pd.DataFrame(df_data)
            
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Time": st.column_config.TimeColumn("Time", format="HH:mm:ss"),
                    "Status": st.column_config.TextColumn("Status", width="small"),
                    "P&L": st.column_config.NumberColumn("P&L", format="$%.2f"),
                    "Reason": st.column_config.TextColumn("Signal Reason", width="medium")
                }
            )
            
            # Detailed view expander
            with st.expander("📋 Detailed Journal View"):
                for entry in entries:
                    with st.container():
                        st.markdown("---")
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.markdown(f"**🆔 Trade ID:** `{entry['trade_id']}`")
                            st.markdown(f"**📊 Signal:** {entry['signal_type']} - {entry['symbol']}")
                            st.markdown(f"**📈 Direction:** {entry['side']}")
                            st.markdown(f"**⏰ Entry Time:** {entry['entry_time']}")
                            if entry['analysis']:
                                st.markdown(f"**🔍 Analysis:** {entry['analysis'][:100]}...")
                        
                        with col2:
                            st.markdown(f"**💰 Entry Price:** {entry['entry_price']:.5f}")
                            st.markdown(f"**🛑 Stop Loss:** {entry['sl_price']:.5f}")
                            st.markdown(f"**🎯 Take Profit:** {entry['tp_price']:.5f}")
                            st.markdown(f"**📦 Units:** {entry['units']:,}")
                            st.markdown(f"**⚠️ Risk:** {entry['risk_pct']:.1f}% (${entry['risk_amount_usd']:.2f})")
                        
                        with col3:
                            st.markdown(f"**📊 Status:** {entry['status']}")
                            if entry['exit_time']:
                                st.markdown(f"**⏰ Exit Time:** {entry['exit_time']}")
                                st.markdown(f"**💸 Exit Price:** {entry['exit_price']:.5f}")
                                st.markdown(f"**💰 P&L:** ${entry['realized_pnl_usd']:.2f}")
                                st.markdown(f"**📈 R Multiple:** {entry['realized_r']:.2f}R")
                            else:
                                st.markdown("**Status:** Position still open")
        else:
            st.info(f"No journal entries found for {selected_date}")
            st.markdown("Journal entries are created automatically when SCALP signals are auto-executed via OANDA.")
    
    except ImportError:
        st.error("❌ Journal functionality not available. Please ensure journal module is properly installed.")
    except Exception as e:
        st.error(f"❌ Error loading journal: {e}")

# Settings Page
elif st.session_state.page == "settings":
    st.title("⚙️ Settings")
    
    # Load current settings
    settings_file = Path("settings.json")
    current_settings = {"min_confidence": 0.7, "scalp_min_confidence": 0.65}  # Different thresholds
    
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                current_settings = json.load(f)
        except:
            pass
    
    st.subheader("Signal Filtering")
    
    # SCALP trading confidence setting
    scalp_min_confidence = st.slider(
        "SCALP Trading - Minimum Confidence Threshold (%)",
        min_value=50.0,
        max_value=90.0,
        value=current_settings.get("scalp_min_confidence", 65.0),
        step=1.0,
        help="Only show SCALP trading signals with confidence above this threshold (lower threshold for frequency)"
    )
    
    st.subheader("Trading Strategy Settings")
    
    # SCALP trading settings - Primary Focus
    scalp_enabled = st.checkbox(
        "Enable SCALP Trading Signal Detection",
        value=current_settings.get("scalp_enabled", True),
        help="Enable detection of high-frequency scalp trading signals with 1H context and 15M execution"
    )
    
    if scalp_enabled:
        st.info("✅ SCALP signals will be generated every 15 minutes")
        st.write("**SCALP Trading Pipeline Features:**")
        st.write("• 1-hour context analysis with 15-minute execution")
        st.write("• High-frequency scalping setups")
        st.write("• Quick profit targets (15-30 pips)")
        st.write("• Auto-trading integration with OANDA")
        st.write("• Journal tracking for all trades")
    else:
        st.warning("⚠️ SCALP signal detection is disabled")
        
    # Auto-trading settings for SCALP
    auto_trading_enabled = st.checkbox(
        "Enable Auto-Trading for SCALP Signals",
        value=current_settings.get("auto_trading_enabled", False),
        help="Automatically execute SCALP trades via OANDA when high-confidence signals are detected"
    )
    
    if auto_trading_enabled:
        st.success("🤖 Auto-trading is ENABLED for SCALP signals")
        st.write("**Auto-Trading Features:**")
        st.write("• Automatic order placement via OANDA API")
        st.write("• Journal entry creation for all trades")
        st.write("• Risk management with stop-loss and take-profit")
        st.write("• 15-minute sync for trade status updates")
    else:
        st.warning("⚠️ DAY trading signal detection is disabled")
    
    # SCALP trading settings
    scalp_enabled = st.checkbox(
        "Enable SCALP Trading Signal Detection",
        value=current_settings.get("scalp_enabled", True),
        help="Enable detection of scalping signals with 1H context and 15M execution"
    )
    
    if scalp_enabled:
        st.info("✅ SCALP signals will be generated every 15 minutes")
        st.write("**SCALP Trading Pipeline Features:**")
        st.write("• 1-hour context analysis with 15-minute execution")
        st.write("• Fast scalping patterns (2R-3R targets)")
        st.write("• Higher frequency trading")
        st.write("• Tighter stop losses and take profits")
    else:
        st.warning("⚠️ SCALP trading signal detection is disabled")
    
    # Save settings
    col1, col2 = st.columns([1, 1])
    
    with col1:
        if st.button("Save Settings"):
            new_settings = {
                "scalp_min_confidence": scalp_min_confidence,
                "scalp_enabled": scalp_enabled,
                "auto_trading_enabled": auto_trading_enabled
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