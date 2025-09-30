from smc_signals.storage.database import DatabaseManager

db = DatabaseManager()
signals = db.get_signals(days_back=7)

print(f"Found {len(signals)} signals")
if signals:
    for i, s in enumerate(signals[:3]):
        print(f"Signal {i+1}:")
        print(f"  Symbol: {s['symbol']}")
        print(f"  Confidence: {s['confidence']}")
        print(f"  Risk Reward: {s['risk_reward']}")
        if 'sl_pips' in s:
            print(f"  SL Pips: {s['sl_pips']}")
            print(f"  TP Pips: {s['tp_pips']}")
        print()