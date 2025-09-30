import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
from pathlib import Path

from smc_signals.config import Config
from smc_signals.storage.database import Database
from smc_signals.scheduler import start_scheduler, stop_scheduler

# Page configuration
st.set_page_config(
    page_title="SMC Signals Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Initialize config and database
config = Config()
db = Database(config.database_url)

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
    
    # Scheduler status
    st.subheader("Scheduler Status")
    scheduler_lock_file = Path("scheduler.lock")
    if scheduler_lock_file.exists():
        st.success("🟢 Scheduler Running")
        if st.button("Stop Scheduler"):
            stop_scheduler()
            st.rerun()
    else:
        st.error("🔴 Scheduler Stopped")
        if st.button("Start Scheduler"):
            start_scheduler()
            st.rerun()

# Dashboard Page
if st.session_state.page == "dashboard":
    st.title("📈 SMC Signals Dashboard")
    
    # Auto-refresh
    if "auto_refresh" not in st.session_state:
        st.session_state.auto_refresh = True
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.write("**Live Signal Dashboard**")
    
    with col2:
        auto_refresh = st.checkbox("Auto-refresh (30s)", value=st.session_state.auto_refresh)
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
    today = current_time.date()
    signals = db.get_signals(start_date=today, end_date=today)
    
    if not signals.empty:
        # Filter by confidence
        filtered_signals = signals[signals['confidence'] >= min_confidence]
        
        # Display signal count
        total_signals = len(signals)
        high_confidence_signals = len(filtered_signals)
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Signals Today", total_signals)
        with col2:
            st.metric("High Confidence", high_confidence_signals)
        with col3:
            st.metric("Success Rate", f"{filtered_signals['confidence'].mean():.1%}" if not filtered_signals.empty else "N/A")
        with col4:
            next_run = current_time.replace(minute=(current_time.minute // 15 + 1) * 15, second=0, microsecond=0)
            if next_run.minute == 60:
                next_run = next_run.replace(hour=next_run.hour + 1, minute=0)
            minutes_to_next = int((next_run - current_time).total_seconds() / 60)
            st.metric("Next Run", f"{minutes_to_next} min")
        
        # Signals table
        st.subheader("Today's Signals")
        
        if not filtered_signals.empty:
            # Sort by timestamp (most recent first)
            display_signals = filtered_signals.sort_values('timestamp', ascending=False).copy()
            
            # Format for display
            display_signals['Time'] = pd.to_datetime(display_signals['timestamp']).dt.strftime('%H:%M')
            display_signals['Symbol'] = display_signals['symbol']
            display_signals['Signal'] = display_signals['signal_type'].str.upper()
            display_signals['Confidence'] = display_signals['confidence'].apply(lambda x: f"{x:.1%}")
            display_signals['Price'] = display_signals['price'].apply(lambda x: f"{x:.4f}")
            
            # Display table
            st.dataframe(
                display_signals[['Time', 'Symbol', 'Signal', 'Confidence', 'Price']],
                use_container_width=True,
                hide_index=True
            )
            
            # Chart
            if len(display_signals) > 1:
                st.subheader("Signal Distribution")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Signal type distribution
                    signal_counts = display_signals['Signal'].value_counts()
                    fig_pie = px.pie(
                        values=signal_counts.values,
                        names=signal_counts.index,
                        title="Signal Types"
                    )
                    st.plotly_chart(fig_pie, use_container_width=True)
                
                with col2:
                    # Confidence over time
                    fig_conf = px.line(
                        display_signals.sort_values('timestamp'),
                        x='Time',
                        y='confidence',
                        title="Confidence Over Time",
                        markers=True
                    )
                    fig_conf.update_yaxis(tickformat='.1%')
                    st.plotly_chart(fig_conf, use_container_width=True)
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
            next_run = current_time.replace(minute=(current_time.minute // 15 + 1) * 15, second=0, microsecond=0)
            if next_run.minute == 60:
                next_run = next_run.replace(hour=next_run.hour + 1, minute=0)
            minutes_to_next = int((next_run - current_time).total_seconds() / 60)
            st.metric("Next Run", f"{minutes_to_next} min")
    
    # Auto-refresh functionality
    if auto_refresh:
        # Auto refresh every 30 seconds
        time.sleep(30)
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
        "Minimum Confidence Threshold",
        min_value=0.0,
        max_value=1.0,
        value=current_settings.get("min_confidence", 0.6),
        step=0.05,
        help="Only show signals with confidence above this threshold"
    )
    
    # Save settings
    if st.button("Save Settings"):
        new_settings = {
            "min_confidence": min_confidence
        }
        
        try:
            with open(settings_file, 'w') as f:
                json.dump(new_settings, f, indent=2)
            st.success("Settings saved successfully!")
        except Exception as e:
            st.error(f"Error saving settings: {e}")
    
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
        st.write(f"• Database: {config.database_url}")
        if config.telegram_enabled:
            st.write("• Telegram: ✅ Enabled")
        else:
            st.write("• Telegram: ❌ Disabled")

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