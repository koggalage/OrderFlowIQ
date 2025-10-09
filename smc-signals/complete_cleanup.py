#!/usr/bin/env python3
"""
Complete system cleanup for fresh scalping module run
"""
import os
import sqlite3
import shutil
from pathlib import Path

def clean_databases():
    """Clean all databases"""
    print("🗄️ CLEANING DATABASES")
    print("======================")
    
    # Clean signals database
    signals_db = Path("signals.db")
    if signals_db.exists():
        try:
            conn = sqlite3.connect(signals_db)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM signals")
            count = cursor.fetchone()[0]
            
            cursor.execute("DELETE FROM signals")
            conn.commit()
            conn.close()
            
            print(f"✅ Cleaned {count} signals from signals.db")
        except Exception as e:
            print(f"❌ Error cleaning signals.db: {e}")
    
    # Clean journal database
    journal_db = Path("journal.db")
    if journal_db.exists():
        try:
            conn = sqlite3.connect(journal_db)
            cursor = conn.cursor()
            
            # Get counts
            cursor.execute("SELECT COUNT(*) FROM journal_entries")
            entry_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM journal_events")
            event_count = cursor.fetchone()[0]
            
            # Clean tables
            cursor.execute("DELETE FROM journal_entries")
            cursor.execute("DELETE FROM journal_events")
            
            conn.commit()
            conn.close()
            
            print(f"✅ Cleaned {entry_count} journal entries and {event_count} events")
        except Exception as e:
            print(f"❌ Error cleaning journal.db: {e}")

def clean_cached_data():
    """Clean cached market data (optional)"""
    print("\n📊 CLEANING CACHED MARKET DATA")
    print("===============================")
    
    data_dir = Path("data")
    if data_dir.exists():
        data_files = list(data_dir.glob("*.parquet"))
        print(f"📈 Found {len(data_files)} cached market data files")
        
        choice = input("🤔 Do you want to clear cached market data? (y/N): ").strip().lower()
        
        if choice in ['y', 'yes']:
            for file in data_files:
                try:
                    file.unlink()
                    print(f"🗑️ Deleted {file.name}")
                except Exception as e:
                    print(f"❌ Error deleting {file.name}: {e}")
            print(f"✅ Cleared {len(data_files)} market data files")
        else:
            print("⏭️ Keeping cached market data files")
    else:
        print("📭 No data directory found")

def clean_old_models():
    """Clean old trained models (optional)"""
    print("\n🤖 CLEANING OLD MODELS")
    print("=======================")
    
    models_dir = Path("models")
    if models_dir.exists():
        model_files = list(models_dir.glob("*.joblib"))
        feature_files = list(models_dir.glob("*.json"))
        total_files = len(model_files) + len(feature_files)
        
        if total_files > 0:
            print(f"🧠 Found {len(model_files)} model files and {len(feature_files)} feature files")
            
            choice = input("🤔 Do you want to clear old models? (y/N): ").strip().lower()
            
            if choice in ['y', 'yes']:
                for file in model_files + feature_files:
                    try:
                        file.unlink()
                        print(f"🗑️ Deleted {file.name}")
                    except Exception as e:
                        print(f"❌ Error deleting {file.name}: {e}")
                print(f"✅ Cleared {total_files} model files")
            else:
                print("⏭️ Keeping existing model files")
        else:
            print("📭 No model files found")
    else:
        print("📭 No models directory found")

def clean_logs_and_pid():
    """Clean log files and PID files"""
    print("\n📋 CLEANING LOGS AND PID FILES")
    print("===============================")
    
    # Clean run logs
    run_logs = Path("run_logs.json")
    if run_logs.exists():
        try:
            with open(run_logs, 'w') as f:
                f.write('[]')
            print("✅ Reset run_logs.json")
        except Exception as e:
            print(f"❌ Error cleaning run_logs.json: {e}")
    
    # Clean PID files
    pid_files = ["scheduler_service.pid"]
    for pid_file in pid_files:
        pid_path = Path(pid_file)
        if pid_path.exists():
            try:
                pid_path.unlink()
                print(f"✅ Removed {pid_file}")
            except Exception as e:
                print(f"❌ Error removing {pid_file}: {e}")

def clean_cache_directories():
    """Clean Python cache directories"""
    print("\n🐍 CLEANING PYTHON CACHE")
    print("=========================")
    
    cache_dirs = []
    for root, dirs, files in os.walk('.'):
        for dir_name in dirs:
            if dir_name == '__pycache__':
                cache_dirs.append(Path(root) / dir_name)
    
    if cache_dirs:
        print(f"📁 Found {len(cache_dirs)} __pycache__ directories")
        for cache_dir in cache_dirs:
            try:
                shutil.rmtree(cache_dir)
                print(f"🗑️ Deleted {cache_dir}")
            except Exception as e:
                print(f"❌ Error deleting {cache_dir}: {e}")
        print(f"✅ Cleaned {len(cache_dirs)} cache directories")
    else:
        print("📭 No cache directories found")

def main():
    """Main cleaning function"""
    print("🧹 COMPLETE SYSTEM CLEANUP FOR FRESH SCALPING")
    print("==============================================")
    print()
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    print(f"📁 Working directory: {os.getcwd()}")
    print()
    
    # Always clean databases, logs, and cache
    clean_databases()
    clean_logs_and_pid()
    clean_cache_directories()
    
    # Optional cleaning
    clean_cached_data()
    clean_old_models()
    
    print("\n🎉 COMPLETE CLEANUP FINISHED!")
    print("==============================")
    print("✅ System is now ready for fresh scalping module run")
    print()
    print("📋 RECOMMENDED NEXT STEPS:")
    print("1. Start scalp scheduler: python scalp_scheduler.py")
    print("2. Start dashboard: streamlit run streamlit_app.py")
    print("3. Monitor signals and auto-trading in the dashboard")
    print()
    print("🚀 Happy scalping!")

if __name__ == "__main__":
    main()