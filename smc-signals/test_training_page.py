#!/usr/bin/env python3
"""
Test script to identify model training page issues
"""

import sys
import traceback
from datetime import datetime
import pandas as pd

def test_model_training_components():
    """Test individual components of the model training page"""
    print("🧪 Testing Model Training Page Components...")
    
    try:
        # Test imports
        print("1. Testing imports...")
        from smc_signals.config import get_settings
        from smc_signals.storage.database import db
        from smc_signals.cli.retrain import retrain_model
        print("   ✅ All imports successful")
        
        # Test database connection
        print("2. Testing database connection...")
        latest_run = db.get_latest_model_run()
        print(f"   ✅ Database connected, latest run: {latest_run is not None}")
        
        # Test datetime operations
        if latest_run:
            print("3. Testing datetime operations...")
            trained_at = pd.to_datetime(latest_run["created_at"])
            hours_ago = (pd.Timestamp.now() - trained_at).total_seconds() / 3600
            print(f"   ✅ Datetime calculation successful: {hours_ago:.1f}h ago")
            
            # Test metrics access
            print("4. Testing metrics access...")
            metrics = latest_run.get("metrics", {})
            config = latest_run.get("config", {})
            print(f"   ✅ Metrics and config accessible: {len(metrics)} metrics, {len(config)} config items")
        
        # Test settings
        print("5. Testing settings...")
        settings = get_settings()
        print(f"   ✅ Settings loaded: {len(settings.symbols)} symbols")
        
        print("\n🎉 All components working correctly!")
        
    except Exception as e:
        print(f"\n❌ Error found: {e}")
        print("\nFull traceback:")
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = test_model_training_components()
    sys.exit(0 if success else 1)