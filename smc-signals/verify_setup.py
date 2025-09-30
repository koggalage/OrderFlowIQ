#!/usr/bin/env python3
"""
SMC Signals - Installation and setup verification script.

This script verifies that all components are properly installed and configured.
"""

import sys
import importlib
from pathlib import Path
import warnings

warnings.filterwarnings("ignore")

def check_python_version():
    """Check Python version compatibility."""
    print("Checking Python version...")
    
    if sys.version_info < (3, 11):
        print(f"❌ Python 3.11+ required, but you have {sys.version}")
        return False
    else:
        print(f"✅ Python {sys.version.split()[0]} (compatible)")
        return True

def check_required_packages():
    """Check if all required packages are installed."""
    print("\nChecking required packages...")
    
    required_packages = [
        "pandas", "numpy", "yfinance", "pyarrow", "scipy",
        "scikit-learn", "joblib", "streamlit", "plotly",
        "sqlalchemy", "pydantic", "optuna"
    ]
    
    optional_packages = [
        ("lightgbm", "LightGBM for primary ML model"),
        ("xgboost", "XGBoost as fallback ML model"),
        ("shap", "SHAP for model explanations")
    ]
    
    all_good = True
    
    # Check required packages
    for package in required_packages:
        try:
            importlib.import_module(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} (required)")
            all_good = False
    
    # Check optional packages
    for package, description in optional_packages:
        try:
            importlib.import_module(package)
            print(f"✅ {package} ({description})")
        except ImportError:
            print(f"⚠️  {package} (optional: {description})")
    
    return all_good

def check_project_structure():
    """Check if project structure is correct."""
    print("\nChecking project structure...")
    
    project_root = Path(__file__).parent
    
    required_files = [
        "smc_signals/__init__.py",
        "smc_signals/config.py",
        "smc_signals/data/__init__.py",
        "smc_signals/smc/__init__.py",
        "smc_signals/ml/__init__.py",
        "smc_signals/storage/__init__.py",
        "smc_signals/cli/__init__.py",
        "smc_signals/backtest/__init__.py",
        "smc_signals/utils/__init__.py",
        "streamlit_app.py",
        "requirements.txt",
        "README.md",
        "Makefile"
    ]
    
    all_good = True
    
    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path}")
            all_good = False
    
    return all_good

def check_smc_signals_import():
    """Check if SMC signals package can be imported."""
    print("\nChecking SMC signals package import...")
    
    try:
        import smc_signals
        print(f"✅ smc_signals package imported successfully")
        print(f"   Version: {getattr(smc_signals, '__version__', 'unknown')}")
        
        # Test individual modules
        modules = ["config", "data", "smc", "ml", "storage", "cli", "backtest", "utils"]
        
        for module in modules:
            try:
                importlib.import_module(f"smc_signals.{module}")
                print(f"✅ smc_signals.{module}")
            except ImportError as e:
                print(f"❌ smc_signals.{module}: {e}")
                return False
        
        return True
        
    except ImportError as e:
        print(f"❌ Failed to import smc_signals: {e}")
        return False

def check_configuration():
    """Check configuration setup."""
    print("\nChecking configuration...")
    
    try:
        from smc_signals.config import settings
        
        print(f"✅ Configuration loaded")
        print(f"   Symbols: {settings.symbols}")
        print(f"   Timeframe: {settings.timeframe}")
        print(f"   Data path: {settings.data_path}")
        print(f"   Models path: {settings.models_path}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

def check_data_functionality():
    """Check data fetching functionality."""
    print("\nChecking data functionality...")
    
    try:
        from smc_signals.data.fetch import fetch_ohlcv_data
        from datetime import datetime, timedelta
        
        # Try to fetch a small amount of data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=2)
        
        print("   Testing data fetch (this may take a moment)...")
        data = fetch_ohlcv_data("EURUSD", lookback_days=2, timeframe="1h")
        
        if len(data) > 0:
            print(f"✅ Data fetch successful ({len(data)} rows)")
            return True
        else:
            print("⚠️  Data fetch returned no data (may be normal)")
            return True
            
    except Exception as e:
        print(f"❌ Data functionality error: {e}")
        return False

def check_streamlit_app():
    """Check if Streamlit app can be loaded."""
    print("\nChecking Streamlit app...")
    
    streamlit_file = Path(__file__).parent / "streamlit_app.py"
    
    if not streamlit_file.exists():
        print("❌ streamlit_app.py not found")
        return False
    
    try:
        # Basic syntax check
        with open(streamlit_file) as f:
            compile(f.read(), streamlit_file, 'exec')
        
        print("✅ Streamlit app syntax check passed")
        print("   To run: streamlit run streamlit_app.py")
        return True
        
    except SyntaxError as e:
        print(f"❌ Streamlit app syntax error: {e}")
        return False
    except Exception as e:
        print(f"⚠️  Streamlit app check warning: {e}")
        return True

def main():
    """Run all verification checks."""
    print("🔍 SMC Signals Setup Verification")
    print("=" * 50)
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", check_required_packages),
        ("Project Structure", check_project_structure),
        ("Package Import", check_smc_signals_import),
        ("Configuration", check_configuration),
        ("Data Functionality", check_data_functionality),
        ("Streamlit App", check_streamlit_app)
    ]
    
    results = {}
    
    for check_name, check_func in checks:
        print(f"\n{check_name}:")
        print("-" * 20)
        results[check_name] = check_func()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 VERIFICATION SUMMARY")
    print("=" * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for check_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{check_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n🎉 All checks passed! Your SMC Signals installation is ready.")
        print("\nNext steps:")
        print("1. Run: streamlit run streamlit_app.py")
        print("2. Or train a model: python retrain.py")
        print("3. Or generate signals: python score.py")
    else:
        print(f"\n⚠️  Some checks failed. Please review the errors above.")
        print("\nTry:")
        print("1. pip install -r requirements.txt")
        print("2. Check that you're in the correct directory")
        print("3. Ensure Python 3.11+ is installed")

if __name__ == "__main__":
    main()