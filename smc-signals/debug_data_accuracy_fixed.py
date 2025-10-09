#!/usr/bin/env python3
"""
Debug data accuracy between yfinance and OANDA for the NZDUSD signal at 13:30 SGT.
"""
import pandas as pd
from datetime import datetime, timedelta
import pytz
from smc_signals.data.unified_fetch import fetch_unified_data
from smc_signals.config import get_settings

def check_nzdusd_data():
    """Check NZDUSD data around 13:30 SGT on Oct 8, 2025."""
    
    print("🔍 DEBUGGING NZDUSD DATA ACCURACY (FIXED)")
    print("=" * 50)
    
    # Singapore time for the signal, then convert to UTC for OANDA
    sg_tz = pytz.timezone('Asia/Singapore')
    utc_tz = pytz.UTC
    
    signal_time_sg = sg_tz.localize(datetime(2025, 10, 8, 13, 30, 0))
    signal_time_utc = signal_time_sg.astimezone(utc_tz)
    
    print(f"📅 Signal Time SGT: {signal_time_sg.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"📅 Signal Time UTC: {signal_time_utc.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"🎯 FVG Level: 0.57471")
    print(f"📊 Entry Level: 0.57451")
    
    config = get_settings()
    print(f"📡 Current Data Source: {config.data_source}")
    
    symbol = "NZDUSD=X"
    timeframe = "15m"
    
    print(f"\n📈 Fetching {symbol} {timeframe} data...")
    
    try:
        # Get data around signal time - use UTC times
        start_time = signal_time_utc - timedelta(hours=2)
        end_time = signal_time_utc + timedelta(hours=1)
        
        data = fetch_unified_data(
            symbol=symbol,
            interval=timeframe,
            start_date=start_time,
            end_date=end_time
        )
        
        if data is not None and not data.empty:
            print(f"✅ Got {len(data)} candles")
            
            # Convert to Singapore time for display
            if 'datetime' in data.columns:
                data['sg_time'] = pd.to_datetime(data['datetime']).dt.tz_convert('Asia/Singapore')
            else:
                data['sg_time'] = data.index.tz_convert('Asia/Singapore')
            
            # Find candles around signal time
            print(f"\n📊 NZDUSD Candles around {signal_time_sg.strftime('%H:%M SGT')}:")
            print("-" * 80)
            
            for idx, row in data.tail(10).iterrows():
                sg_time = row['sg_time'] if 'sg_time' in row else idx
                
                # Check if price touched FVG level
                high = row['high']
                low = row['low']
                close = row['close']
                
                touched_fvg = low <= 0.57471 <= high
                
                print(f"{sg_time.strftime('%m-%d %H:%M')} | "
                      f"H:{high:.5f} L:{low:.5f} C:{close:.5f} | "
                      f"FVG Touch: {'✅' if touched_fvg else '❌'}")
                
                if touched_fvg:
                    print(f"  🎯 FVG LEVEL 0.57471 WAS TOUCHED!")
            
            # Check latest price
            latest = data.iloc[-1]
            latest_time = latest['sg_time'] if 'sg_time' in latest else data.index[-1]
            print(f"\n📍 Latest Price: {latest['close']:.5f} at {latest_time.strftime('%H:%M SGT')}")
            
        else:
            print("❌ No data received")
            
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n💡 RECOMMENDATIONS:")
    print(f"1. Fix OANDA timezone formatting issue")
    print(f"2. Verify your current charts match the data")
    print(f"3. Check if you're looking at the same timeframe (15m)")
    print(f"4. Consider broker spread differences")

if __name__ == "__main__":
    check_nzdusd_data()