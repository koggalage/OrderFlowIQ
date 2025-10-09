#!/usr/bin/env python3
"""
Live Signal Monitor
Monitor fresh signals as they're generated
"""

import sqlite3
import time
import os
from datetime import datetime

def monitor_live_signals():
    """Monitor signals in real-time"""
    print(f"🔄 Starting Live Signal Monitor...")
    print(f"Press Ctrl+C to stop\n")
    
    last_count = 0
    
    while True:
        try:
            if os.path.exists('signals.db'):
                conn = sqlite3.connect('signals.db')
                cursor = conn.cursor()
                
                # Get current signal count
                cursor.execute("SELECT COUNT(*) FROM signals")
                current_count = cursor.fetchone()[0]
                
                # Check for new signals
                if current_count > last_count:
                    new_signals = current_count - last_count
                    
                    # Get the newest signals
                    cursor.execute("""
                        SELECT symbol, direction, confidence, entry_price, stop_loss, take_profit, created_at 
                        FROM signals 
                        ORDER BY created_at DESC 
                        LIMIT ?
                    """, (new_signals,))
                    
                    signals = cursor.fetchall()
                    
                    print(f"🚨 {new_signals} NEW SIGNAL{'S' if new_signals > 1 else ''}!")
                    print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
                    
                    for signal in signals:
                        symbol, direction, confidence, entry, sl, tp, created_at = signal
                        
                        # Calculate R:R
                        if entry and sl and tp:
                            risk = abs(entry - sl)
                            reward = abs(tp - entry)
                            rr = reward / risk if risk > 0 else 0
                        else:
                            rr = 0
                            
                        print(f"📊 {symbol} {direction}")
                        print(f"   Entry: {entry:.5f} | SL: {sl:.5f} | TP: {tp:.5f}")
                        print(f"   R:R: 1:{rr:.2f} | Confidence: {confidence:.1f}%")
                        print(f"   Time: {created_at}")
                        print()
                    
                    last_count = current_count
                
                # Show current stats
                if current_count > 0:
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total,
                            AVG(confidence) as avg_conf,
                            COUNT(DISTINCT symbol) as symbols
                        FROM signals 
                        WHERE DATE(created_at) = DATE('now')
                    """)
                    stats = cursor.fetchone()
                    total, avg_conf, symbols = stats
                    
                    print(f"\r📈 Today: {total} signals | {symbols} pairs | Avg confidence: {avg_conf:.1f}% | {datetime.now().strftime('%H:%M:%S')}", end="")
                
                conn.close()
            else:
                print(f"\r⏳ Waiting for signals database... {datetime.now().strftime('%H:%M:%S')}", end="")
            
            time.sleep(5)  # Check every 5 seconds
            
        except KeyboardInterrupt:
            print(f"\n\n✋ Signal monitoring stopped")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    monitor_live_signals()