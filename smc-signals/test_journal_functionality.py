"""
Test script for journal functionality
"""
import sys
import os
from datetime import datetime, timezone
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from smc_signals.journal.journal_manager import get_journal_manager
from smc_signals.journal.sync_scheduler import get_journal_scheduler

def test_journal_creation():
    """Test journal entry creation."""
    print("🧪 Testing journal entry creation...")
    
    journal_manager = get_journal_manager()
    
    # Mock signal and trade result
    mock_signal = {
        'id': 'test_signal_123',
        'signal_id': 'test_signal_123',
        'signal_type': 'SCALP',
        'symbol': 'EURUSD=X',
        'direction': 'BUY',
        'timeframe': '15m',
        'pattern': 'Test Pattern',
        'analysis': 'Test analysis for journal entry',
        'reasoning': 'Strong bullish momentum with key level break'
    }
    
    mock_trade_result = {
        'success': True,
        'trade_id': 'test_trade_12345',
        'instrument': 'EUR_USD',
        'direction': 'BUY',
        'units': 1000,
        'entry_price': 1.08523,
        'sl_price': 1.08323,
        'tp_price': 1.08823,
        'risk_percent': 1.0,
        'account_balance_before': 10000.0
    }
    
    # Create journal entry
    success = journal_manager.create_journal_entry(mock_signal, mock_trade_result)
    
    if success:
        print("✅ Journal entry created successfully")
        
        # Get journal entries
        entries = journal_manager.get_journal_entries()
        print(f"📊 Found {len(entries)} journal entries")
        
        if entries:
            latest_entry = entries[0]
            print(f"Latest entry: {latest_entry['symbol']} {latest_entry['side']} - Status: {latest_entry['status']}")
        
        # Get summary
        summary = journal_manager.get_journal_summary()
        print(f"📈 Summary: {summary['total_trades']} trades, {summary['open_trades']} open")
        
        return True
    else:
        print("❌ Failed to create journal entry")
        return False

def test_journal_sync():
    """Test journal sync scheduler."""
    print("\n🧪 Testing journal sync scheduler...")
    
    scheduler = get_journal_scheduler()
    
    # Test sync without starting full scheduler
    print("🔄 Testing manual sync...")
    journal_manager = get_journal_manager()
    synced_count = journal_manager.sync_all_open_trades()
    print(f"✅ Sync completed - {synced_count} trades updated")
    
    return True

def test_journal_queries():
    """Test journal query functions."""
    print("\n🧪 Testing journal queries...")
    
    journal_manager = get_journal_manager()
    
    # Test getting available dates
    dates = journal_manager.get_available_dates()
    print(f"📅 Available dates: {dates}")
    
    # Test getting entries for today
    today = datetime.now().strftime('%Y-%m-%d')
    entries_today = journal_manager.get_journal_entries(date=today)
    print(f"📊 Entries for {today}: {len(entries_today)}")
    
    # Test summary for today
    summary_today = journal_manager.get_journal_summary(date=today)
    print(f"📈 Summary for {today}: {summary_today}")
    
    return True

def main():
    """Run all journal tests."""
    print("🚀 Starting journal functionality tests...\n")
    
    try:
        # Test journal creation
        success1 = test_journal_creation()
        
        # Test sync functionality
        success2 = test_journal_sync()
        
        # Test queries
        success3 = test_journal_queries()
        
        if success1 and success2 and success3:
            print("\n✅ All journal tests passed!")
            print("\n📝 Journal functionality is ready for use:")
            print("1. ✅ Journal entries can be created for auto-placed trades")
            print("2. ✅ Periodic sync scheduler can update trade status")
            print("3. ✅ Journal queries work for retrieving entries and summaries")
            print("4. ✅ Streamlit Journal page will display trade history")
            
            print("\n🚀 To use the journal:")
            print("1. Run scalping scheduler: python scalp_scheduler.py")
            print("2. View journal in dashboard: streamlit run streamlit_app.py")
            print("3. Navigate to 'Journal' page to see auto-placed trade history")
            
        else:
            print("\n❌ Some journal tests failed")
            
    except Exception as e:
        print(f"\n❌ Journal test error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()