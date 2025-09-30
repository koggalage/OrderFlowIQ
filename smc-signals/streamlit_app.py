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
                st.info("📅 Signals are being generated every 3 minutes (testing mode)")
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
        
        # Display signal count
        total_signals = len(signals)
        high_confidence_signals = len(filtered_signals)
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Signals Today", total_signals)
        with col2:
            st.metric("High Confidence", high_confidence_signals)
        with col3:
            st.metric("Avg Confidence", f"{filtered_signals['confidence'].mean():.1f}%" if not filtered_signals.empty else "N/A")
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
        
        # Signals table
        st.subheader("Today's Signals")
        
        if not filtered_signals.empty:
            # Sort by created_at (most recent first)
            display_signals = filtered_signals.sort_values('created_at', ascending=False).copy()
            
            # Format for display with proper handling of missing fields
            display_signals['Time'] = pd.to_datetime(display_signals['created_at']).dt.strftime('%H:%M')
            display_signals['Symbol'] = display_signals['symbol']
            display_signals['Signal'] = display_signals['direction'].str.upper()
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
            
            # Display enhanced table
            st.dataframe(
                display_signals[['Time', 'Symbol', 'Signal', 'Confidence', 'Entry', 'SL Pips', 'TP Pips', 'R:R', 'Risk %']],
                width='stretch',
                hide_index=True
            )
            
            # Detailed signal view
            st.subheader("Signal Details")
            
            # Create expandable sections for each signal
            for idx, signal in display_signals.iterrows():
                with st.expander(f"{signal['Symbol']} {signal['Signal']} - {signal['Time']} (Confidence: {signal['Confidence']})"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write("**Entry Details:**")
                        st.write(f"Entry Price: {signal['Entry']}")
                        if 'entry_reason' in signal:
                            st.write(f"Entry Reason: {signal['entry_reason']}")
                    
                    with col2:
                        st.write("**Risk Management:**")
                        st.write(f"Stop Loss: {signal['stop_loss']:.4f}")
                        st.write(f"SL Distance: {signal['SL Pips']} pips")
                        if 'sl_reason' in signal:
                            st.write(f"SL Reason: {signal['sl_reason']}")
                    
                    with col3:
                        st.write("**Profit Target:**")
                        st.write(f"Take Profit: {signal['take_profit']:.4f}")
                        st.write(f"TP Distance: {signal['TP Pips']} pips")
                        if 'tp_reason' in signal:
                            st.write(f"TP Reason: {signal['tp_reason']}")
                    
                    # Risk metrics
                    st.write("**Risk Metrics:**")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Risk:Reward", signal['R:R'])
                    with col2:
                        st.metric("Risk %", signal['Risk %'])
                    with col3:
                        if 'breakeven_win_rate' in signal:
                            st.metric("Breakeven Win Rate", f"{signal['breakeven_win_rate']:.1%}")
                    with col4:
                        if 'reward_percentage' in signal:
                            st.metric("Reward %", f"{signal['reward_percentage']:.2f}%")
            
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
                    st.plotly_chart(fig_pie, width='stretch')
                
                with col2:
                    # Confidence over time
                    fig_conf = px.line(
                        display_signals.sort_values('created_at'),
                        x='Time',
                        y='confidence',
                        title="Confidence Over Time",
                        markers=True
                    )
                    fig_conf.update_yaxes(tickformat='.1f')
                    st.plotly_chart(fig_conf, width='stretch')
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
        "Minimum Confidence Threshold",
        min_value=0.0,
        max_value=1.0,
        value=current_settings.get("min_confidence", 0.6),
        step=0.05,
        help="Only show signals with confidence above this threshold"
    )
    
    # Save settings
    col1, col2 = st.columns([1, 1])
    
    with col1:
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