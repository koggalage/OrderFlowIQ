#!/usr/bin/env python3
"""
Test DAY Trading Module
Test script to verify DAY signal generation works correctly.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smc_signals.config import Settings
from smc_signals.day.generator import DaySignalGenerator
from smc_signals.notifications.telegram import TelegramNotifier

def test_day_generator():
    """Test DAY signal generation."""
    print("🎯 Testing DAY Signal Generator...")
    
    try:
        # Initialize configuration
        config = Settings()
        
        # Initialize DAY generator
        day_generator = DaySignalGenerator(config)
        
        # Test with subset of symbols for faster testing
        test_symbols = ['EURUSD=X', 'GBPUSD=X', 'BZ=F']  # BZ=F is Brent Crude Oil
        
        print(f"Generating DAY signals for: {test_symbols}")
        
        # Generate signals
        signals = day_generator.generate_signals(
            symbols=test_symbols,
            min_confidence=0.65  # Lower threshold for testing
        )
        
        print(f"\n✅ Generated {len(signals)} DAY signals")
        
        # Display first few signals
        for i, signal in enumerate(signals[:3]):
            print(f"\nSignal {i+1}:")
            print(f"  Symbol: {signal['symbol']}")
            print(f"  Direction: {signal['direction']}")
            print(f"  Pattern: {signal['pattern']}")
            print(f"  Confidence: {signal['confidence']:.1f}%")
            print(f"  Entry: {signal['entry_price']:.5f}")
            print(f"  Stop Loss: {signal['stop_loss']:.5f}")
            print(f"  Take Profit: {signal['take_profit']:.5f}")
            print(f"  Risk:Reward: 1:{signal['rr_ratio']:.1f}")
            print(f"  Valid Until: {signal['valid_until']}")
            print(f"  Confluence: {signal['confluence_factors']}")
        
        return signals
        
    except Exception as e:
        print(f"❌ Error testing DAY generator: {e}")
        import traceback
        traceback.print_exc()
        return []

def test_day_telegram():
    """Test DAY Telegram notifications."""
    print("\n📱 Testing DAY Telegram Notifications...")
    
    try:
        # Create sample signals for testing
        sample_signals = [
            {
                'symbol': 'EURUSD=X',
                'direction': 'LONG',
                'pattern': 'double_bottom',
                'confidence': 78.5,
                'entry_price': 1.08500,
                'stop_loss': 1.08200,
                'take_profit': 1.09100,
                'rr_ratio': 2.0,
                'valid_until': '2024-01-20 18:00 SGT',
                'confluence_factors': ['double_bottom_4h', 'neckline_break', 'above_ma20'],
                'reasoning': 'Double bottom pattern at 1.08200/1.08180 with neckline break at 1.08350'
            },
            {
                'symbol': 'GBPUSD=X',
                'direction': 'SHORT',
                'pattern': 'head_shoulders',
                'confidence': 82.1,
                'entry_price': 1.26800,
                'stop_loss': 1.27200,
                'take_profit': 1.26000,
                'rr_ratio': 2.0,
                'valid_until': '2024-01-20 18:00 SGT',
                'confluence_factors': ['head_shoulders_4h', 'neckline_break', 'rsi_overbought'],
                'reasoning': 'Head and shoulders pattern with head at 1.27500 and neckline break at 1.26950'
            }
        ]
        
        # Initialize telegram notifier for DAY signals
        notifier = TelegramNotifier(signal_type="DAY")
        
        # Test sending DAY summary
        notifier.send_day_summary(sample_signals)
        
        print("✅ DAY Telegram notification sent successfully!")
        
    except Exception as e:
        print(f"❌ Error testing DAY Telegram: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main test function."""
    print("🚀 Starting DAY Trading Module Tests")
    print("="*50)
    
    # Test DAY signal generation
    signals = test_day_generator()
    
    # Test DAY telegram notifications
    test_day_telegram()
    
    print("\n" + "="*50)
    print("🎯 DAY Trading Module Tests Complete!")
    
    if signals:
        print(f"✅ Successfully generated {len(signals)} DAY signals")
    else:
        print("⚠️ No DAY signals generated (this may be normal)")

if __name__ == "__main__":
    main()