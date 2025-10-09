from smc_signals.scheduler.scheduler import SignalScheduler
from smc_signals.config import Settings

print('🧪 Testing Fixed Message Formats...')
print('=' * 50)

try:
    config = Settings()
    scheduler = SignalScheduler(config)
    
    print('📊 Testing DAY signal generation and notifications...')
    scheduler.run_day_signal_generation()
    
    print('\n⚡ Testing SCALP signal generation and notifications...')
    scheduler.run_scalp_signal_generation()
    
    print('\n✅ Both systems tested!')
    print('📱 Check Telegram for:')
    print('   - DAY messages: Should be sent ONCE with full details')
    print('   - SCALP messages: Should use same format as DAY (no "... and X more")')
    
except Exception as e:
    print(f'❌ Error: {e}')
    import traceback
    traceback.print_exc()