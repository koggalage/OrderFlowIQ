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

from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager

# Page configuration
st.set_page_config(
    page_title="SCALP Trading Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Initialize config and database
config = Settings()
db = DatabaseManager(Path(config.db_path))

# Custom CSS for enhanced styling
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

/* Control button sizes */
div[data-testid="stButton"] > button {
    height: 38px !important;
    min-height: 38px !important;
    max-height: 38px !important;
    font-size: 14px !important;
    padding: 0.25rem 0.75rem !important;
    white-space: nowrap !important;
}
</style>
""", unsafe_allow_html=True)

# Helper function to create signal tables
def create_signal_table_with_details_button(signals_df, signal_type):
    """Create a signal table with details buttons."""
    if signals_df.empty:
        st.info(f"No {signal_type} signals found.")
        return
    
    # Display columns
    display_columns = ['Time', 'Symbol', 'Signal', 'Confidence', 'Entry', 'SL Pips', 'TP Pips', 'R:R']
    
    for idx, signal in signals_df.iterrows():
        col1, col2, col3, col4, col5, col6, col7, col8, col9 = st.columns([1, 1.5, 1, 1, 1, 1, 1, 1, 1])
        
        with col1:
            st.write(signal['Time'])
        with col2:
            st.write(signal['Symbol'])
        with col3:
            direction = signal['Signal']
            color = "🟢" if direction == "BUY" else "🔴"
            st.write(f"{color} {direction}")
        with col4:
            st.write(signal['Confidence'])
        with col5:
            st.write(signal['Entry'])
        with col6:
            st.write(signal['SL Pips'])
        with col7:
            st.write(signal['TP Pips'])
        with col8:
            st.write(signal['R:R'])
        with col9:
            if st.button("📋", key=f"details_{signal_type}_{idx}", help="View details"):
                st.info(f"Signal details for {signal['Symbol']} {signal['Signal']}")

# Sidebar navigation
with st.sidebar:
    st.title("⚡ SCALP Signals")
    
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
    
    # Note about SCALP focus
    st.info("💡 **SCALP TRADING MODE** - Only scalp signals are active")

# Main content based on selected page
if st.session_state.page == "scalp_trading":
    st.title("⚡ SCALP Trading Dashboard - OrderFlowIQ v2.0")
    
    # Auto-refresh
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
    
    # SCALP Trading Status
    st.subheader("⚡ SCALP Trading Status")
    
    st.info("🎯 **SCALP TRADING MODE** - Only scalp signals are active")
    st.write("**To start signal generation:** Run `python scalp_scheduler.py` in terminal")
    st.write("**Signal frequency:** Every 15 minutes for real-time scalping opportunities")
    st.write("**Auto-trading:** Enabled for high-confidence SCALP signals")
    st.write("**Journal tracking:** All trades are automatically logged")
    
    # Get min confidence from settings
    settings_file = Path("settings.json")
    min_confidence = 0.65  # Lower threshold for SCALP trading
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
    
    # Calculate next SCALP run (every 15 minutes)
    minutes_to_next = 15 - (current_minute % 15)
    if minutes_to_next == 15:
        minutes_to_next = 0
    
    next_hour = current_time.hour
    next_minute = (current_minute // 15 + 1) * 15
    if next_minute >= 60:
        next_minute = 0
        next_hour = (next_hour + 1) % 24
    
    next_target = f"{next_hour:02d}:{next_minute:02d}"
    
    st.info(f"📊 **SCALP TRADING MODE** | Last updated: {current_time.strftime('%H:%M:%S')} | Next SCALP Run: {minutes_to_next} min (at {next_target}) | Min confidence: {min_confidence}")
    
    # Get today's SCALP signals
    signals_list = db.get_signals(days_back=1)  # Get last 1 day of signals
    scalp_signals = [s for s in signals_list if s.get('signal_type') == 'SCALP'] if signals_list else []
    signals = pd.DataFrame(scalp_signals) if scalp_signals else pd.DataFrame()
    
    if not signals.empty:
        # Filter by confidence
        signals = signals[signals['confidence'] >= min_confidence * 100]
        filtered_signals = signals[signals['confidence'] >= min_confidence]
        
        if not filtered_signals.empty:
            # Sort by created_at (most recent first)
            display_signals = filtered_signals.sort_values('created_at', ascending=False).copy()
            
            # Format for display
            display_signals['Time'] = pd.to_datetime(display_signals['created_at']).dt.strftime('%H:%M')
            display_signals['Symbol'] = display_signals['symbol']
            display_signals['Type'] = display_signals.get('signal_type', 'SCALP').str.upper()
            display_signals['Signal'] = display_signals['direction'].str.upper()
            display_signals['Pattern'] = display_signals.get('pattern', '').fillna('')
            display_signals['Timeframe'] = display_signals.get('timeframe', '15m').fillna('15m')
            display_signals['Confidence'] = display_signals['confidence'].apply(lambda x: f"{x:.1f}%")
            display_signals['Entry'] = display_signals['entry_price'].apply(lambda x: f"{x:.4f}")
            
            # Calculate SL and TP Pips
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
            
            # SCALP signals section
            st.markdown("## ⚡ SCALP Trading Signals - High-Frequency Analysis")
            st.markdown("*Fast scalping with 1H context and 15M execution*")
            st.markdown("---")
            
            # SCALP-specific metrics
            scalp_filtered = display_signals[display_signals['Type'] == 'SCALP']
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total SCALP Signals Today", len(scalp_filtered))
            with col2:
                st.metric("High Confidence SCALP", len(scalp_filtered[scalp_filtered['confidence'] >= min_confidence]) if not scalp_filtered.empty else 0)
            with col3:
                avg_conf = f"{scalp_filtered['confidence'].mean():.1f}%" if not scalp_filtered.empty else "N/A"
                st.metric("Avg SCALP Confidence", avg_conf)
            with col4:
                st.metric("Next SCALP Run", f"{minutes_to_next} min")
            
            st.markdown("---")
            
            if not scalp_filtered.empty:
                st.info(f"⚡ **{len(scalp_filtered)} SCALP signals** detected today with fast execution patterns")
                create_signal_table_with_details_button(scalp_filtered, "SCALP")
            else:
                st.info("No SCALP signals found today. SCALP signals are generated every 15 minutes.")
        
        else:
            st.info("⏳ No SCALP signals available with current confidence threshold. Lower the threshold in Settings or wait for new signals.")
    
    else:
        st.info("⏳ No SCALP signals found today. SCALP signals are generated every 15 minutes.")
    
    # Auto-refresh functionality
    if st.session_state.scalp_auto_refresh:
        time.sleep(2)
        st.rerun()

elif st.session_state.page == "journal":
    st.title("📔 Trading Journal")
    st.info("Journal functionality for SCALP trades - track your performance")
    
elif st.session_state.page == "settings":
    st.title("⚙️ Settings")
    
    # Load current settings
    settings_file = Path("settings.json")
    current_settings = {}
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
        help="Only show SCALP trading signals with confidence above this threshold"
    )
    
    st.subheader("Trading Strategy Settings")
    
    # SCALP trading settings
    scalp_enabled = st.checkbox(
        "Enable SCALP Trading Signal Detection",
        value=current_settings.get("scalp_enabled", True),
        help="Enable detection of high-frequency scalp trading signals"
    )
    
    if scalp_enabled:
        st.info("✅ SCALP signals will be generated every 15 minutes")
        st.write("**SCALP Trading Pipeline Features:**")
        st.write("• High-frequency scalping setups")
        st.write("• Quick profit targets (15-30 pips)")
        st.write("• Auto-trading integration with OANDA")
        st.write("• Journal tracking for all trades")
    else:
        st.warning("⚠️ SCALP signal detection is disabled")
    
    # Save settings
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Save Settings"):
            new_settings = {
                "scalp_min_confidence": scalp_min_confidence,
                "scalp_enabled": scalp_enabled
            }
            
            try:
                with open(settings_file, 'w') as f:
                    json.dump(new_settings, f, indent=2)
                st.success("Settings saved successfully!")
            except Exception as e:
                st.error(f"Error saving settings: {e}")

elif st.session_state.page == "logs":
    st.title("📋 System Logs")
    st.info("System logs for SCALP trading operations")

else:
    st.error("Unknown page selected")