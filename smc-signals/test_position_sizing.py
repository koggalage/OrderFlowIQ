#!/usr/bin/env python3
"""
Test Updated Position Sizing Logic
Real-time OANDA account balance with 1% risk management
"""
from smc_signals.config import get_settings
from smc_signals.trading.oanda_trading import OandaTradingClient

def test_position_sizing():
    print("🧮 Testing Updated Position Sizing Logic (0.5% Risk)")
    print("=" * 50)
    
    # Initialize OANDA client
    config = get_settings()
    client = OandaTradingClient(config.oanda_account_id, config.oanda_api_key, config.oanda_base_url)
    
    # Get current account status
    print("💰 Current Account Status:")
    account = client.get_account_details()
    if account:
        print(f"   Balance: ${account['balance']:,.2f}")
        print(f"   Available Margin: ${account['available_balance']:,.2f}")
        print(f"   0.5% Risk Amount: ${account['balance'] * 0.005:.2f}")
        print(f"   Open Trades: {account['open_trades']}")
    else:
        print("   ❌ Failed to get account details")
        return
    
    # Test symbols to calculate position sizes
    test_symbols = [
        ('EUR_USD', 'LONG', 1.0500),
        ('GBP_USD', 'LONG', 1.2500),
        ('USD_JPY', 'LONG', 150.00),
        ('XAU_USD', 'LONG', 4057.47)  # Current Gold price
    ]
    
    print(f"\n📊 Position Size Calculations (0.5% Risk = ${account['balance'] * 0.005:.2f}):")
    print("-" * 60)
    
    for instrument, direction, price in test_symbols:
        print(f"\n🔍 {instrument} - {direction} @ {price}")
        
        # Get current prices for more accurate calculation
        current_prices = client.get_current_prices(instrument)
        if current_prices:
            actual_price = current_prices['ask'] if direction == 'LONG' else current_prices['bid']
            print(f"   Current Price: {actual_price}")
        else:
            actual_price = price
            print(f"   Using Test Price: {actual_price}")
        
        # Calculate position size
        try:
            sl_pips = 5 if instrument == 'XAU_USD' else 20  # $5 for Gold, 20 pips for forex
            units = client.calculate_position_size(instrument, direction, actual_price, sl_pips)
            
            if units != 0:
                # Calculate margin requirement
                if instrument == 'XAU_USD':
                    margin_rate = 0.05  # 5% for Gold
                else:
                    margin_rate = 0.02 if not instrument.endswith('_JPY') else 0.025
                
                required_margin = abs(units) * actual_price * margin_rate
                risk_amount = account['balance'] * 0.005  # 0.5% risk
                
                print(f"   ✅ Position Size: {units:,.0f} units")
                print(f"   💵 Margin Required: ${required_margin:.2f}")
                print(f"   ⚠️  Risk Amount: ${risk_amount:.2f} (0.5%)")
                print(f"   📏 SL Distance: {sl_pips} {'USD' if instrument == 'XAU_USD' else 'pips'}")
            else:
                print(f"   ❌ No position - insufficient margin or invalid calculation")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 50)
    print("✅ Position sizing test completed")

if __name__ == "__main__":
    test_position_sizing()