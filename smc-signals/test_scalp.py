"""Test SCALP signal generation."""
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.config import get_settings

config = get_settings()
generator = ScalpSignalGenerator(config)

print('Testing SCALP signal generation...')
signals = generator.generate_signals(['EURUSD=X'], min_confidence=0.5)
print(f'Generated {len(signals)} SCALP signals')

for signal in signals[:3]:  # Show first 3 signals
    print(f"Signal: {signal['symbol']} {signal['direction']} {signal.get('pattern', 'N/A')} - {signal['confidence']:.1f}%")
    print(f"  Entry: {signal['entry_price']:.5f}, SL: {signal['stop_loss']:.5f}, TP: {signal['take_profit']:.5f}")
    print(f"  Valid until: {signal.get('valid_until', 'N/A')}")
    print()