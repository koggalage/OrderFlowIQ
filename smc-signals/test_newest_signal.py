from smc_signals.storage.database import DatabaseManager

db = DatabaseManager()
signals = db.get_signals(days_back=1)

# Sort by created_at to get newest first
signals_sorted = sorted(signals, key=lambda x: x['created_at'], reverse=True)

print(f"Found {len(signals_sorted)} signals, showing newest 3:")
for i, s in enumerate(signals_sorted[:3]):
    print(f"\nSignal {i+1} (created: {s['created_at']}):")
    print(f"  Symbol: {s['symbol']}")
    print(f"  Direction: {s['direction']}")
    print(f"  Confidence: {s['confidence']}")
    print(f"  Risk Reward: {s['risk_reward']}")
    print(f"  Entry Price: {s['entry_price']}")
    print(f"  Stop Loss: {s['stop_loss']}")
    print(f"  Take Profit: {s['take_profit']}")
    print(f"  SL Pips: {s['sl_pips']}")
    print(f"  TP Pips: {s['tp_pips']}")
    if 'entry_reason' in s and s['entry_reason']:
        print(f"  Entry Reason: {s['entry_reason']}")
    if 'sl_reason' in s and s['sl_reason']:
        print(f"  SL Reason: {s['sl_reason']}")
    if 'tp_reason' in s and s['tp_reason']:
        print(f"  TP Reason: {s['tp_reason']}")