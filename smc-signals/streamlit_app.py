import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import subprocess
import sys
import sqlite3
import os
from pathlib import Path
from io import BytesIO
import base64

# PDF generation imports
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager
from smc_signals.trading.oanda_trading import OandaTradingClient

# Page configuration
st.set_page_config(
    page_title="OrderFlowIQ - Professional Trading Dashboard",
    page_icon="📈",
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

/* OrderFlowIQ Header Styling */
.orderflow-header {
    background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
    padding: 1rem;
    border-radius: 10px;
    margin-bottom: 2rem;
    color: white;
    text-align: center;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}

.orderflow-title {
    font-size: 2.5rem;
    font-weight: bold;
    margin: 0;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
}

.orderflow-subtitle {
    font-size: 1.2rem;
    margin: 0.5rem 0 0 0;
    opacity: 0.9;
}

/* Logo styling */
.orderflow-logo {
    max-width: 100px !important;
    max-height: 100px !important;
    width: 100px !important;
    height: 100px !important;
    margin-bottom: 1rem;
    object-fit: contain;
}
</style>
""", unsafe_allow_html=True)

# OrderFlowIQ Header with Logo
def render_orderflow_header():
    """Render the OrderFlowIQ branded header with logo"""
    logo_path = Path("logo.png")
    if logo_path.exists():
        # Convert logo to base64 for embedding
        import base64
        with open(logo_path, "rb") as f:
            logo_data = base64.b64encode(f.read()).decode()
        
        st.markdown(f"""
        <div class="orderflow-header">
            <img src="data:image/png;base64,{logo_data}" class="orderflow-logo" alt="OrderFlowIQ Logo" style="max-width: 100px !important; max-height: 100px !important; width: 100px !important; height: 100px !important;">
            <h1 class="orderflow-title">OrderFlowIQ</h1>
            <p class="orderflow-subtitle">Professional Trading Intelligence Platform</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="orderflow-header">
            <h1 class="orderflow-title">📈 OrderFlowIQ</h1>
            <p class="orderflow-subtitle">Professional Trading Intelligence Platform</p>
        </div>
        """, unsafe_allow_html=True)

# Render the header
render_orderflow_header()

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
    st.title("📈 OrderFlowIQ")
    st.markdown("**Professional Trading Platform**")
    
    # Navigation
    if "page" not in st.session_state:
        st.session_state.page = "scalp_trading"
    
    page = st.radio(
        "Navigate",
        ["SCALP Trading", "Analytics", "Journal", "Settings", "Logs"],
        index=0 if st.session_state.page == "scalp_trading" else
              1 if st.session_state.page == "analytics" else
              2 if st.session_state.page == "journal" else
              3 if st.session_state.page == "settings" else 4
    )
    
    # Map page names to internal keys
    page_mapping = {
        "SCALP Trading": "scalp_trading",
        "Analytics": "analytics",
        "Journal": "journal",
        "Settings": "settings",
        "Logs": "logs"
    }
    st.session_state.page = page_mapping.get(page, "scalp_trading")
    
    # OrderFlowIQ branding note
    st.markdown("---")
    st.info("💡 **SCALP TRADING MODE** - High-frequency trading signals")
    st.markdown("*Powered by OrderFlowIQ Intelligence*")

# Main content based on selected page
if st.session_state.page == "scalp_trading":
    st.title("⚡ SCALP Trading Dashboard")
    st.markdown("**Real-time high-frequency trading signals powered by OrderFlowIQ Intelligence**")
    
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

elif st.session_state.page == "analytics":
    st.title("📊 Analytics Dashboard")
    st.markdown("**Comprehensive trading performance analysis powered by OrderFlowIQ**")
    
    # Helper functions for analytics
    @st.cache_data(ttl=60)
    def get_currency_pair_stats():
        """Get detailed currency pair performance statistics from closed trades only"""
        try:
            import os
            script_dir = os.path.dirname(os.path.abspath(__file__))
            journal_db_path = os.path.join(script_dir, 'journal.db')
            
            if not os.path.exists(journal_db_path):
                return pd.DataFrame()
            
            journal_conn = sqlite3.connect(journal_db_path)
            
            # Get only closed trades with realized P&L
            query = """
                SELECT symbol, side, realized_pnl_usd, status, entry_time, exit_time
                FROM journal_entries 
                WHERE realized_pnl_usd IS NOT NULL 
                AND status IN ('WIN', 'LOSS', 'CLOSED')
                ORDER BY entry_time DESC
            """
            
            trades_df = pd.read_sql_query(query, journal_conn)
            journal_conn.close()
            
            if trades_df.empty:
                return pd.DataFrame()
            
            # Clean up symbol names (remove =X suffix)
            trades_df['symbol'] = trades_df['symbol'].str.replace('=X', '')
            
            # Calculate statistics by currency pair
            stats_list = []
            
            for symbol in trades_df['symbol'].unique():
                symbol_trades = trades_df[trades_df['symbol'] == symbol]
                
                total_trades = len(symbol_trades)
                wins = len(symbol_trades[symbol_trades['realized_pnl_usd'] > 0])
                losses = total_trades - wins
                win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
                
                total_pnl = symbol_trades['realized_pnl_usd'].sum()
                avg_win = symbol_trades[symbol_trades['realized_pnl_usd'] > 0]['realized_pnl_usd'].mean() if wins > 0 else 0
                avg_loss = abs(symbol_trades[symbol_trades['realized_pnl_usd'] <= 0]['realized_pnl_usd'].mean()) if losses > 0 else 0
                
                stats_list.append({
                    'Currency Pair': symbol,
                    'Total Trades': total_trades,
                    'Wins': wins,
                    'Losses': losses,
                    'Win Rate': win_rate,
                    'Total P&L': total_pnl,
                    'Avg Win': avg_win,
                    'Avg Loss': avg_loss
                })
            
            stats_df = pd.DataFrame(stats_list)
            
            # Sort by Total P&L descending
            stats_df = stats_df.sort_values('Total P&L', ascending=False)
            stats_df = stats_df.set_index('Currency Pair')
            
            return stats_df
            
        except Exception as e:
            st.error(f"Error getting currency pair stats: {e}")
            return pd.DataFrame()
    
    def generate_pdf_report(analytics_data):
        """Generate PDF report with OrderFlowIQ branding and logo"""
        if not PDF_AVAILABLE:
            st.error("PDF generation not available. Please install reportlab: pip install reportlab")
            return None
        
        try:
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4)
            
            # Get styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=28,
                spaceAfter=20,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#1e3c72'),
                fontName='Helvetica-Bold'
            )
            
            subtitle_style = ParagraphStyle(
                'SubTitle',
                parent=styles['Heading2'],
                fontSize=16,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#2a5298')
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=16,
                spaceAfter=12,
                textColor=colors.HexColor('#2e8b57')
            )
            
            # Story elements
            story = []
            
            # Add logo if available
            logo_path = Path("logo.png")
            if logo_path.exists():
                try:
                    logo = Image(str(logo_path))
                    logo.drawHeight = 2.5*inch
                    logo.drawWidth = 2.5*inch
                    logo.hAlign = 'CENTER'
                    story.append(logo)
                    story.append(Spacer(1, 0.3*inch))
                except Exception as e:
                    print(f"Could not add logo: {e}")
            
            # Title and branding
            story.append(Paragraph("OrderFlowIQ", title_style))
            story.append(Paragraph("Professional Trading Intelligence Platform", subtitle_style))
            story.append(Paragraph("Analytics Report", styles['Heading2']))
            story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
            story.append(Spacer(1, 0.3*inch))
            
            # Account Overview
            story.append(Paragraph("Account Overview", heading_style))
            account_data = [
                ['Metric', 'Value'],
                ['Account Balance', f"${analytics_data['account']['balance']:.2f}"],
                ['Available Balance', f"${analytics_data['account'].get('available_balance', 0):.2f}"],
                ['Unrealized P&L', f"${analytics_data['account']['pl']:.2f}"],
                ['Open Trades', str(analytics_data['account']['open_trades'])]
            ]
            
            account_table = Table(account_data)
            account_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 10),
                ('BOTTOMPADDING', (0,0), (-1,0), 12),
                ('BACKGROUND', (0,1), (-1,-1), colors.beige),
                ('GRID', (0,0), (-1,-1), 1, colors.black)
            ]))
            story.append(account_table)
            story.append(Spacer(1, 0.2*inch))
            
            # Trading Performance
            story.append(Paragraph("Trading Performance", heading_style))
            perf_data = [
                ['Metric', 'Value'],
                ['Total Signals', str(analytics_data['signals']['total'])],
                ['Total Trades', str(analytics_data['trades']['total'])],
                ['Winning Trades', str(analytics_data['trades']['wins'])],
                ['Losing Trades', str(analytics_data['trades']['losses'])],
                ['Win Rate', f"{analytics_data['performance']['win_rate']:.1f}%"],
                ['Total P&L', f"${analytics_data['performance']['total_pnl']:.2f}"],
                ['Average Win', f"${analytics_data['performance']['avg_win']:.2f}"],
                ['Average Loss', f"${analytics_data['performance']['avg_loss']:.2f}"]
            ]
            
            perf_table = Table(perf_data)
            perf_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 10),
                ('BOTTOMPADDING', (0,0), (-1,0), 12),
                ('BACKGROUND', (0,1), (-1,-1), colors.beige),
                ('GRID', (0,0), (-1,-1), 1, colors.black)
            ]))
            story.append(perf_table)
            story.append(Spacer(1, 0.2*inch))
            
            # Currency Pair Performance
            story.append(Paragraph("Currency Pair Performance", heading_style))
            pair_stats = get_currency_pair_stats()
            
            if pair_stats is not None and not pair_stats.empty:
                pair_data = [['Currency Pair', 'Total Trades', 'Wins', 'Losses', 'Win Rate', 'Total P&L']]
                
                for idx, row in pair_stats.iterrows():
                    pair_data.append([
                        str(idx),
                        str(row['Total Trades']),
                        str(row['Wins']),
                        str(row['Losses']),
                        f"{row['Win Rate']:.1f}%",
                        f"${row['Total P&L']:.2f}"
                    ])
                
                pair_table = Table(pair_data)
                pair_table.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.grey),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0,0), (-1,0), 9),
                    ('BOTTOMPADDING', (0,0), (-1,0), 12),
                    ('BACKGROUND', (0,1), (-1,-1), colors.beige),
                    ('GRID', (0,0), (-1,-1), 1, colors.black)
                ]))
                story.append(pair_table)
            else:
                story.append(Paragraph("No closed trades found.", styles['Normal']))
            
            story.append(Spacer(1, 0.3*inch))
            
            # Footer
            story.append(Paragraph("This report was generated by OrderFlowIQ - Professional Trading Analytics", 
                                 ParagraphStyle('Footer', parent=styles['Normal'], 
                                              fontSize=8, alignment=TA_CENTER, 
                                              textColor=colors.grey)))
            
            # Build PDF
            doc.build(story)
            buffer.seek(0)
            return buffer.getvalue()
            
        except Exception as e:
            st.error(f"Error generating PDF: {e}")
            return None
    
    @st.cache_data(ttl=60)
    def get_analytics_data():
        """Get comprehensive analytics data from databases"""
        data = {
            'signals': {'total': 0, 'today': 0, 'active': 0},
            'trades': {'total': 0, 'wins': 0, 'losses': 0, 'open': 0},
            'performance': {'total_pnl': 0.0, 'win_rate': 0.0, 'avg_win': 0.0, 'avg_loss': 0.0},
            'account': {'balance': 0.0, 'available': 0.0, 'pl': 0.0, 'open_trades': 0},
            'recent_signals': [],
            'hourly_signals': {},
            'symbol_performance': {}
        }
        
        try:
            # Use absolute paths to ensure we're reading the correct databases
            import os
            script_dir = os.path.dirname(os.path.abspath(__file__))
            signals_db_path = os.path.join(script_dir, 'signals.db')
            journal_db_path = os.path.join(script_dir, 'journal.db')
            
            # Get signals data
            if os.path.exists(signals_db_path):
                signals_conn = sqlite3.connect(signals_db_path)
                signals_df = pd.read_sql_query("""
                    SELECT signal_id, symbol, direction, confidence, created_at, 
                           signal_type, outcome, outcome_pips, setup_type
                    FROM signals 
                    ORDER BY created_at DESC
                """, signals_conn)
                signals_conn.close()
            else:
                signals_df = pd.DataFrame()  # Empty dataframe if no signals database
            
            if not signals_df.empty:
                data['signals']['total'] = len(signals_df)
                today = datetime.now().date()
                signals_df['created_date'] = pd.to_datetime(signals_df['created_at']).dt.date
                data['signals']['today'] = len(signals_df[signals_df['created_date'] == today])
                data['signals']['active'] = len(signals_df[signals_df['outcome'].isna()])
                
                # Hourly signal distribution
                signals_df['hour'] = pd.to_datetime(signals_df['created_at']).dt.hour
                data['hourly_signals'] = signals_df['hour'].value_counts().to_dict()
                
                # Recent signals
                data['recent_signals'] = signals_df.head(10).to_dict('records')
            
            # Get journal data
            if os.path.exists(journal_db_path):
                journal_conn = sqlite3.connect(journal_db_path)
                trades_df = pd.read_sql_query("""
                    SELECT trade_id, signal_id, symbol, side, entry_price, exit_price,
                           sl_price, tp_price, realized_pnl_usd, realized_r, status,
                           entry_time, exit_time, signal_type
                    FROM journal_entries 
                    ORDER BY entry_time DESC
                """, journal_conn)
                journal_conn.close()
            else:
                trades_df = pd.DataFrame()  # Empty dataframe if no journal database
            
            if not trades_df.empty:
                data['trades']['total'] = len(trades_df)
                data['trades']['open'] = len(trades_df[trades_df['status'] == 'OPEN'])
                
                # Only count closed trades for win/loss stats (trades with realized P&L)
                closed_trades = trades_df[
                    (trades_df['realized_pnl_usd'].notna()) & 
                    (trades_df['status'].isin(['WIN', 'LOSS', 'CLOSED']))
                ]
                
                if not closed_trades.empty:
                    wins = len(closed_trades[closed_trades['realized_pnl_usd'] > 0])
                    losses = len(closed_trades[closed_trades['realized_pnl_usd'] <= 0])
                    
                    data['trades']['wins'] = wins
                    data['trades']['losses'] = losses
                    
                    # Performance metrics
                    data['performance']['total_pnl'] = closed_trades['realized_pnl_usd'].sum()
                    if len(closed_trades) > 0:
                        data['performance']['win_rate'] = (wins / len(closed_trades)) * 100
                    
                    if wins > 0:
                        winning_trades = closed_trades[closed_trades['realized_pnl_usd'] > 0]
                        data['performance']['avg_win'] = winning_trades['realized_pnl_usd'].mean()
                    
                    if losses > 0:
                        losing_trades = closed_trades[closed_trades['realized_pnl_usd'] <= 0]
                        data['performance']['avg_loss'] = abs(losing_trades['realized_pnl_usd'].mean())
                    
                    # Symbol performance
                    symbol_perf = closed_trades.groupby('symbol').agg({
                        'realized_pnl_usd': ['sum', 'count'],
                        'trade_id': 'count'
                    }).round(2)
                    data['symbol_performance'] = symbol_perf.to_dict() if not symbol_perf.empty else {}
                else:
                    # No closed trades yet - all are open
                    data['trades']['wins'] = 0
                    data['trades']['losses'] = 0
                    data['performance']['total_pnl'] = 0.0
                    data['performance']['win_rate'] = 0.0
                    data['performance']['avg_win'] = 0.0
                    data['performance']['avg_loss'] = 0.0
            
            # Get OANDA account data if available
            try:
                oanda_client = OandaTradingClient()
                account_details = oanda_client.get_account_details()
                if account_details:
                    data['account'] = account_details
                else:
                    # Set default values if no account details returned
                    data['account'] = {
                        'balance': 0.0,
                        'available_balance': 0.0,
                        'pl': 0.0,
                        'open_trades': 0
                    }
            except Exception as e:
                print(f"Could not connect to OANDA: {e}")
                # Set default values if OANDA connection fails
                data['account'] = {
                    'balance': 0.0,
                    'available_balance': 0.0,
                    'pl': 0.0,
                    'open_trades': 0
                }
            
        except Exception as e:
            st.error(f"Error loading analytics data: {e}")
            print(f"Analytics error details: {e}")  # Debug print
        
        return data
    
    # Get analytics data
    analytics = get_analytics_data()
    
    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Overview", "🎯 Signals", "💰 Trading", "📊 Performance"])
    
    with tab1:
        st.subheader("📈 Trading Overview")
        
        # Key metrics in columns
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric(
                "Total Signals",
                analytics['signals']['total'],
                delta=f"+{analytics['signals']['today']} today"
            )
        
        with col2:
            st.metric(
                "Total Trades", 
                analytics['trades']['total'],
                delta=f"{analytics['trades']['open']} open"
            )
        
        with col3:
            win_rate = analytics['performance']['win_rate']
            st.metric(
                "Win Rate",
                f"{win_rate:.1f}%",
                delta=f"Target: 65%"
            )
        
        with col4:
            total_pnl = analytics['performance']['total_pnl']
            pnl_color = "normal" if total_pnl >= 0 else "inverse"
            st.metric(
                "Total P&L",
                f"${total_pnl:.2f}",
                delta=f"{'Profit' if total_pnl >= 0 else 'Loss'}",
                delta_color=pnl_color
            )
        
        with col5:
            account_balance = analytics['account']['balance']
            available_balance = analytics['account'].get('available_balance', analytics['account'].get('marginAvailable', 0))
            st.metric(
                "Account Balance",
                f"${account_balance:.2f}",
                delta=f"Available: ${available_balance:.2f}"
            )
        
        st.divider()
        
        # Charts row
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🕒 Signal Generation by Hour")
            if analytics['hourly_signals']:
                hours = list(range(24))
                signal_counts = [analytics['hourly_signals'].get(h, 0) for h in hours]
                
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=hours,
                    y=signal_counts,
                    name="Signals",
                    marker_color='#1f77b4'
                ))
                fig.update_layout(
                    title="Signal Distribution by Hour",
                    xaxis_title="Hour (UTC)",
                    yaxis_title="Number of Signals",
                    height=300,
                    showlegend=False
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No signal data available")
        
        with col2:
            st.subheader("📊 Win/Loss Distribution")
            if analytics['trades']['wins'] > 0 or analytics['trades']['losses'] > 0:
                labels = ['Wins', 'Losses', 'Open']
                values = [analytics['trades']['wins'], analytics['trades']['losses'], analytics['trades']['open']]
                colors = ['#2e8b57', '#dc143c', '#ffa500']
                
                fig = go.Figure(data=[go.Pie(
                    labels=labels, 
                    values=values,
                    marker_colors=colors,
                    hole=0.4
                )])
                fig.update_layout(
                    title="Trade Outcomes",
                    height=300,
                    showlegend=True
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No trade outcome data available")
    
    with tab2:
        st.subheader("🎯 Signal Analysis")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Active Signals", analytics['signals']['active'])
        with col2:
            st.metric("Today's Signals", analytics['signals']['today'])
        with col3:
            if analytics['signals']['total'] > 0:
                avg_confidence = sum(s.get('confidence', 0) for s in analytics['recent_signals'][:10]) / min(10, len(analytics['recent_signals']))
                st.metric("Avg Confidence", f"{avg_confidence:.1f}%")
            else:
                st.metric("Avg Confidence", "N/A")
        
        st.subheader("🔥 Recent Signals")
        if analytics['recent_signals']:
            signals_df = pd.DataFrame(analytics['recent_signals'])
            signals_df['created_at'] = pd.to_datetime(signals_df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
            
            display_cols = ['signal_id', 'symbol', 'direction', 'confidence', 'setup_type', 'created_at', 'outcome']
            if all(col in signals_df.columns for col in display_cols):
                st.dataframe(
                    signals_df[display_cols].head(10),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.dataframe(signals_df.head(10), use_container_width=True, hide_index=True)
        else:
            st.info("No recent signals found")
    
    with tab3:
        st.subheader("💰 Trading Performance")
        
        # Trading metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Open Positions", analytics['trades']['open'])
        with col2:
            st.metric("Winning Trades", analytics['trades']['wins'])
        with col3:
            st.metric("Losing Trades", analytics['trades']['losses'])
        with col4:
            if analytics['performance']['avg_win'] > 0 and analytics['performance']['avg_loss'] > 0:
                profit_factor = analytics['performance']['avg_win'] / analytics['performance']['avg_loss']
                st.metric("Profit Factor", f"{profit_factor:.2f}")
            else:
                st.metric("Profit Factor", "N/A")
        
        # OANDA Account Status
        st.subheader("🏦 OANDA Account Status")
        if analytics['account']['balance'] > 0:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Balance", f"${analytics['account']['balance']:.2f}")
            with col2:
                available_balance = analytics['account'].get('available_balance', 0.0)
                st.metric("Available", f"${available_balance:.2f}")
            with col3:
                st.metric("Unrealized P&L", f"${analytics['account']['pl']:.2f}")
        else:
            st.warning("OANDA account data not available")
    
    with tab4:
        st.subheader("📊 Performance Analytics")
        
        # Add PDF export button at the top
        col_export, col_refresh = st.columns([1, 4])
        
        with col_export:
            if st.button("📄 Export PDF Report", help="Download comprehensive analytics report"):
                # Generate PDF report
                pdf_data = generate_pdf_report(analytics)
                if pdf_data:
                    st.download_button(
                        label="Download Report",
                        data=pdf_data,
                        file_name=f"OrderFlowIQ_Analytics_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                        mime="application/pdf"
                    )
                else:
                    st.error("Failed to generate PDF report")
        
        # Currency Pair Performance Table
        st.subheader("💱 Currency Pair Performance (Closed Trades Only)")
        
        # Get detailed currency pair statistics
        pair_stats = get_currency_pair_stats()
        
        if pair_stats is not None and not pair_stats.empty:
            # Format the dataframe for better display
            display_df = pair_stats.copy()
            display_df['Win Rate'] = display_df['Win Rate'].apply(lambda x: f"{x:.1f}%")
            display_df['Total P&L'] = display_df['Total P&L'].apply(lambda x: f"${x:.2f}")
            display_df['Avg Win'] = display_df['Avg Win'].apply(lambda x: f"${x:.2f}" if x > 0 else "N/A")
            display_df['Avg Loss'] = display_df['Avg Loss'].apply(lambda x: f"${x:.2f}" if x > 0 else "N/A")
            
            # Color-code the dataframe
            def color_pnl(val):
                if 'N/A' in str(val):
                    return ''
                try:
                    numeric_val = float(str(val).replace('$', '').replace('%', ''))
                    if '$' in str(val):  # P&L values
                        return 'background-color: #d4edda' if numeric_val > 0 else 'background-color: #f8d7da'
                    elif '%' in str(val):  # Win rate
                        return 'background-color: #d4edda' if numeric_val >= 50 else 'background-color: #f8d7da'
                except:
                    return ''
                return ''
            
            styled_df = display_df.style.applymap(color_pnl, subset=['Win Rate', 'Total P&L'])
            st.dataframe(styled_df, use_container_width=True, hide_index=False)
            
            # Summary statistics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_trades = pair_stats['Total Trades'].sum()
                st.metric("Total Closed Trades", f"{total_trades:,}")
            
            with col2:
                total_wins = pair_stats['Wins'].sum()
                overall_win_rate = (total_wins / total_trades * 100) if total_trades > 0 else 0
                st.metric("Overall Win Rate", f"{overall_win_rate:.1f}%")
            
            with col3:
                total_pnl = pair_stats['Total P&L'].sum()
                st.metric("Total P&L", f"${total_pnl:.2f}")
            
            with col4:
                profitable_pairs = len(pair_stats[pair_stats['Total P&L'] > 0])
                total_pairs = len(pair_stats)
                st.metric("Profitable Pairs", f"{profitable_pairs}/{total_pairs}")
            
        else:
            st.info("No closed trades found. Start trading to see currency pair performance!")
        
        st.divider()
        
        # Performance summary (existing content)
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Average Win",
                f"${analytics['performance']['avg_win']:.2f}" if analytics['performance']['avg_win'] > 0 else "N/A"
            )
        
        with col2:
            st.metric(
                "Average Loss", 
                f"${analytics['performance']['avg_loss']:.2f}" if analytics['performance']['avg_loss'] > 0 else "N/A"
            )
        
        with col3:
            open_pct = (analytics['trades']['open'] / max(analytics['trades']['total'], 1)) * 100
            st.metric("Open Position %", f"{open_pct:.1f}%")
        
        # Symbol performance
        st.subheader("💱 Performance by Symbol")
        if analytics['symbol_performance']:
            st.info("Symbol performance breakdown will be displayed here when trade data is available")
        else:
            st.info("No symbol performance data available yet")
        
        # System health
        st.subheader("🔧 System Health")
        
        health_col1, health_col2, health_col3 = st.columns(3)
        
        with health_col1:
            # Check if databases exist
            signals_db_exists = os.path.exists('signals.db')
            journal_db_exists = os.path.exists('journal.db')
            
            db_status = "🟢 Healthy" if signals_db_exists and journal_db_exists else "🔴 Issues"
            st.metric("Database Status", db_status)
        
        with health_col2:
            # Check OANDA connection
            oanda_status = "🟢 Connected" if analytics['account']['balance'] > 0 else "🔴 Disconnected"
            st.metric("OANDA Status", oanda_status)
        
        with health_col3:
            # Signal generation rate (signals per hour)
            if analytics['signals']['total'] > 0:
                # Rough calculation - could be improved with actual time range
                signals_per_hour = analytics['signals']['today'] / 24 if analytics['signals']['today'] > 0 else 0
                st.metric("Signals/Hour", f"{signals_per_hour:.1f}")
            else:
                st.metric("Signals/Hour", "0")
    
    # Auto-refresh option
    st.divider()
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.info("💡 **Analytics Dashboard** - Real-time trading performance metrics")
    
    with col2:
        if st.button("🔄 Refresh Analytics"):
            st.cache_data.clear()
            st.rerun()

elif st.session_state.page == "journal":
    st.title("📔 Trading Journal")
    st.markdown("**Professional trade tracking and performance analysis powered by OrderFlowIQ**")
    
    # Get journal data
    journal_db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'journal.db')
    
    if os.path.exists(journal_db_path):
        try:
            journal_conn = sqlite3.connect(journal_db_path)
            
            # Get journal entries
            trades_df = pd.read_sql_query("""
                SELECT trade_id, signal_id, symbol, side, entry_price, exit_price,
                       sl_price, tp_price, realized_pnl_usd, realized_r, status,
                       entry_time, exit_time, signal_type, units, risk_pct, 
                       account_balance_before, created_at
                FROM journal_entries 
                ORDER BY created_at DESC
                LIMIT 50
            """, journal_conn)
            
            journal_conn.close()
            
            if not trades_df.empty:
                # Performance summary
                total_trades = len(trades_df)
                open_trades = len(trades_df[trades_df['status'] == 'OPEN'])
                closed_trades = trades_df[trades_df['realized_pnl_usd'].notna()]
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Trades", total_trades)
                with col2:
                    st.metric("Open Trades", open_trades)
                with col3:
                    if not closed_trades.empty:
                        total_pnl = closed_trades['realized_pnl_usd'].sum()
                        st.metric("Total P&L", f"${total_pnl:.2f}")
                    else:
                        st.metric("Total P&L", "$0.00")
                with col4:
                    if not closed_trades.empty:
                        wins = len(closed_trades[closed_trades['realized_pnl_usd'] > 0])
                        win_rate = (wins / len(closed_trades)) * 100
                        st.metric("Win Rate", f"{win_rate:.1f}%")
                    else:
                        st.metric("Win Rate", "0.0%")
                
                st.subheader("📊 Recent Trades")
                
                # Format the dataframe for display
                display_df = trades_df.copy()
                
                # Format prices
                for col in ['entry_price', 'exit_price', 'sl_price', 'tp_price']:
                    if col in display_df.columns:
                        display_df[col] = display_df[col].apply(lambda x: f"{x:.5f}" if pd.notna(x) else "-")
                
                # Format P&L
                if 'realized_pnl_usd' in display_df.columns:
                    display_df['realized_pnl_usd'] = display_df['realized_pnl_usd'].apply(
                        lambda x: f"${x:.2f}" if pd.notna(x) else "-"
                    )
                
                # Format timestamps
                for col in ['entry_time', 'exit_time', 'created_at']:
                    if col in display_df.columns:
                        display_df[col] = pd.to_datetime(display_df[col]).dt.strftime('%Y-%m-%d %H:%M:%S')
                
                # Select columns to display
                display_cols = ['trade_id', 'symbol', 'side', 'entry_price', 'sl_price', 'tp_price', 
                              'status', 'realized_pnl_usd', 'entry_time', 'signal_type']
                
                available_cols = [col for col in display_cols if col in display_df.columns]
                
                st.dataframe(
                    display_df[available_cols], 
                    use_container_width=True,
                    height=400
                )
                
                # Trade details expandable sections
                st.subheader("🔍 Trade Details")
                
                for idx, trade in trades_df.head(10).iterrows():
                    with st.expander(f"Trade {trade['trade_id']} - {trade['symbol']} {trade['side']} ({trade['status']})"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Symbol:** {trade['symbol']}")
                            st.write(f"**Side:** {trade['side']}")
                            st.write(f"**Entry Price:** {trade['entry_price']:.5f}")
                            st.write(f"**Stop Loss:** {trade['sl_price']:.5f}")
                            st.write(f"**Take Profit:** {trade['tp_price']:.5f}")
                            st.write(f"**Units:** {trade['units']}")
                        
                        with col2:
                            st.write(f"**Status:** {trade['status']}")
                            st.write(f"**Risk %:** {trade['risk_pct']:.1f}%")
                            st.write(f"**Signal Type:** {trade['signal_type']}")
                            st.write(f"**Entry Time:** {trade['entry_time']}")
                            if pd.notna(trade['realized_pnl_usd']):
                                st.write(f"**P&L:** ${trade['realized_pnl_usd']:.2f}")
                            if pd.notna(trade['exit_time']):
                                st.write(f"**Exit Time:** {trade['exit_time']}")
            else:
                st.info("📝 No trades in journal yet. Place some trades to see them here!")
                
        except Exception as e:
            st.error(f"Error loading journal data: {e}")
    else:
        st.warning("📝 Journal database not found. Journal entries will appear here after trades are placed.")
    
elif st.session_state.page == "settings":
    st.title("⚙️ Settings")
    st.markdown("**Configure your OrderFlowIQ trading parameters and preferences**")
    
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
    st.markdown("**Real-time system monitoring and operation logs for OrderFlowIQ**")
    st.info("System logs for SCALP trading operations")

else:
    st.error("Unknown page selected")