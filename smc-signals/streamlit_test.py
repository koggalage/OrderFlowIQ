#!/usr/bin/env python3
"""
Simple SMC Signals Dashboard Test
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import sys
import os

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure Streamlit page
st.set_page_config(
    page_title="SMC Signals Dashboard - Test",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main dashboard function"""
    st.title("🚀 SMC Signals Dashboard - Test")
    st.markdown("---")
    
    try:
        # Test database connection
        from smc_signals.storage.database import db
        st.success("✅ Database connection successful")
        
        # Test getting signals
        signals_list = db.get_signals(days_back=1)
        signals = pd.DataFrame(signals_list) if signals_list else pd.DataFrame()
        
        st.info(f"📊 Found {len(signals)} signals in database")
        
        if not signals.empty:
            st.subheader("Recent Signals")
            
            # Show basic info
            display_cols = ['symbol', 'direction', 'confidence', 'entry_price', 'created_at']
            available_cols = [col for col in display_cols if col in signals.columns]
            
            if available_cols:
                st.dataframe(signals[available_cols].head(10), use_container_width=True)
            else:
                st.warning("No displayable columns found")
                st.write("Available columns:", list(signals.columns))
        else:
            st.warning("No signals found in the database")
            
        # Test model loading
        try:
            from smc_signals.ml.train import get_latest_model_version
            model_version = get_latest_model_version()
            if model_version:
                st.success(f"✅ Latest model: {model_version}")
            else:
                st.warning("No trained model found")
        except Exception as e:
            st.error(f"Model loading error: {e}")
            
        # System status
        st.subheader("System Status")
        current_time = datetime.now()
        st.write(f"Current time: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Test configuration
        try:
            from smc_signals.config import get_settings
            settings = get_settings()
            st.success(f"✅ Configuration loaded: {len(settings.symbols)} symbols")
        except Exception as e:
            st.error(f"Configuration error: {e}")
            
    except Exception as e:
        st.error(f"❌ Error: {e}")
        st.exception(e)

if __name__ == "__main__":
    main()