#!/usr/bin/env python3
"""
Test script to verify signal generation process is working correctly.
"""

import sys
from pathlib import Path

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager
from smc_signals.scalp.generator import ScalpSignalGenerator

def test_swing_signals():
    """Test SWING signal generation using score.py"""
    print("🔍 TESTING SWING SIGNAL GENERATION...")
    try:
        import subprocess
        result = subprocess.run([
            'python', 'score.py', 
            '--min-confidence', '30', 
            '--max-signals', '2',
            '--save-to-db'
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ SWING signal generation: SUCCESS")
            lines = result.stdout.strip().split('\n')
            relevant_lines = [line for line in lines if 'Generated' in line or 'Saved' in line]
            for line in relevant_lines[-3:]:  # Show last 3 relevant lines
                print(f"   {line}")
        else:
            print("❌ SWING signal generation: FAILED")
            print(f"   Error: {result.stderr.strip()[:200]}")
            
    except Exception as e:
        print(f"❌ SWING signal generation error: {e}")
    
    print()

def test_scalp_signals():
    """Test SCALP signal generation"""
    print("🔍 TESTING SCALP SIGNAL GENERATION...")
    try:
        config = Settings()
        generator = ScalpSignalGenerator(config)
        
        # Test with a single symbol
        test_symbols = ['EURUSD=X']
        print(f"   Testing with symbols: {test_symbols}")
        
        signals = generator.generate_signals(test_symbols, min_confidence=0.3)
        print(f"✅ SCALP signal generation: SUCCESS")
        print(f"   Generated {len(signals)} signals")
        
        if signals:
            signal = signals[0]
            print(f"   Signal type: {type(signal)}")
            
            if isinstance(signal, dict):
                print(f"   Signal keys: {list(signal.keys())}")
                print(f"   Symbol: {signal.get('symbol', 'N/A')}")
                print(f"   Direction: {signal.get('direction', 'N/A')}")
                print(f"   Confidence: {signal.get('confidence', 'N/A')}")
                print(f"   Signal Type: {signal.get('signal_type', 'N/A')}")
                print(f"   Timeframe: {signal.get('timeframe', 'N/A')}")
            else:
                print(f"   Signal attributes: {[attr for attr in dir(signal) if not attr.startswith('_')]}")
        else:
            print("   No signals generated (normal - depends on market conditions)")
            
    except Exception as e:
        print(f"❌ SCALP signal generation error: {e}")
        import traceback
        traceback.print_exc()
    
    print()

def test_database_operations():
    """Test database operations"""
    print("🔍 TESTING DATABASE OPERATIONS...")
    try:
        config = Settings()
        db = DatabaseManager(Path(config.db_path))
        
        # Check database connection
        current_signals = db.get_signals(days_back=1)
        print(f"✅ Database connection: SUCCESS")
        print(f"   Current signals in DB: {len(current_signals)}")
        
        # Test SCALP signal save
        generator = ScalpSignalGenerator(config)
        signals = generator.generate_signals(['EURUSD=X'], min_confidence=0.1)  # Lower threshold for testing
        
        if signals:
            signal_ids = db.save_signals(signals[:1])  # Save just one
            print(f"✅ Database save: SUCCESS (ID: {signal_ids[0]})")
            
            # Verify it was saved
            saved_signals = db.get_signals(days_back=1)
            print(f"   Total signals after save: {len(saved_signals)}")
        else:
            print("   No signals to save (market dependent)")
            
    except Exception as e:
        print(f"❌ Database operations error: {e}")
        import traceback
        traceback.print_exc()
    
    print()

def test_scheduler_status():
    """Test scheduler status"""
    print("🔍 TESTING SCHEDULER STATUS...")
    try:
        import subprocess
        result = subprocess.run(['python', 'scheduler_service.py', 'status'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ Scheduler status check: SUCCESS")
            print(f"   Status: {result.stdout.strip()}")
        else:
            print("❌ Scheduler status check: FAILED")
            print(f"   Error: {result.stderr.strip()}")
            
    except Exception as e:
        print(f"❌ Scheduler status error: {e}")
    
    print()

def main():
    """Run all tests"""
    print("=" * 60)
    print("🧪 SIGNAL GENERATION PROCESS TEST SUITE")
    print("=" * 60)
    print()
    
    # Run all tests
    test_swing_signals()
    test_scalp_signals()
    test_database_operations()
    test_scheduler_status()
    
    print("=" * 60)
    print("✅ SIGNAL GENERATION TESTING COMPLETE!")
    print("=" * 60)

if __name__ == "__main__":
    main()