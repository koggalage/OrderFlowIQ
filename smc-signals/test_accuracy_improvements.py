#!/usr/bin/env python3
"""
Signal Accuracy Testing and Improvement Validation
Comprehensive testing suite to validate accuracy improvements.
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from smc_signals.day.generator import DaySignalGenerator
from smc_signals.scalp.generator import ScalpSignalGenerator
from smc_signals.config import Settings
from smc_signals.storage.database import DatabaseManager
import pandas as pd
import numpy as np

def test_accuracy_improvements():
    """Test the enhanced accuracy system."""
    print("🔬 SIGNAL ACCURACY IMPROVEMENT TESTING")
    print("=" * 60)
    
    config = Settings()
    
    # Test DAY signal accuracy improvements
    print("\n📊 Testing DAY Signal Accuracy Enhancements...")
    day_generator = DaySignalGenerator(config)
    
    test_symbols = ['EURUSD=X', 'GBPUSD=X', 'USDJPY=X']
    
    try:
        # Generate signals with enhanced system
        day_signals = day_generator.generate_signals(test_symbols, min_confidence=0.70)
        
        print(f"✅ Generated {len(day_signals)} enhanced DAY signals")
        
        if day_signals:
            # Analyze quality improvements
            analyze_signal_quality(day_signals, 'DAY')
            
            # Show sample enhanced signal
            show_sample_signal(day_signals[0], 'DAY')
    
    except Exception as e:
        print(f"❌ DAY signal testing failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Test SCALP signal accuracy improvements
    print("\n⚡ Testing SCALP Signal Accuracy Enhancements...")
    scalp_generator = ScalpSignalGenerator(config)
    
    try:
        # Generate signals with enhanced system
        scalp_signals = scalp_generator.generate_signals(test_symbols, min_confidence=0.65)
        
        print(f"✅ Generated {len(scalp_signals)} enhanced SCALP signals")
        
        if scalp_signals:
            # Analyze quality improvements
            analyze_signal_quality(scalp_signals, 'SCALP')
            
            # Show sample enhanced signal
            show_sample_signal(scalp_signals[0], 'SCALP')
    
    except Exception as e:
        print(f"❌ SCALP signal testing failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Database comparison
    print("\n📈 Database Signal Quality Analysis...")
    try:
        analyze_database_signals(config)
    except Exception as e:
        print(f"❌ Database analysis failed: {e}")

def analyze_signal_quality(signals, signal_type):
    """Analyze the quality of generated signals."""
    print(f"\n🔍 {signal_type} Signal Quality Analysis:")
    print("-" * 40)
    
    if not signals:
        print("   No signals to analyze")
        return
    
    # Confidence analysis
    confidences = [s.get('confidence', 0) for s in signals]
    enhanced_confidences = [s.get('enhanced_confidence', s.get('confidence', 0)) for s in signals]
    
    print(f"   Signal Count: {len(signals)}")
    print(f"   Confidence Range: {min(confidences):.1f}% - {max(confidences):.1f}%")
    print(f"   Average Confidence: {np.mean(confidences):.1f}%")
    
    # Enhancement analysis
    if any('enhanced_confidence' in s for s in signals):
        boost_avg = np.mean([s.get('confidence_boost', 0) for s in signals])
        print(f"   Average Confidence Boost: {boost_avg:+.1f}%")
    
    # Risk-reward analysis
    rr_ratios = [s.get('risk_reward', 0) for s in signals]
    print(f"   Risk:Reward Range: {min(rr_ratios):.1f} - {max(rr_ratios):.1f}")
    print(f"   Average Risk:Reward: {np.mean(rr_ratios):.1f}")
    
    # Filter quality analysis
    if any('filter_quality' in s for s in signals):
        filter_qualities = [s.get('filter_quality', 0) for s in signals]
        print(f"   Filter Quality Range: {min(filter_qualities):.1f} - {max(filter_qualities):.1f}")
        print(f"   Average Filter Quality: {np.mean(filter_qualities):.1f}")
    
    # Quality grade distribution
    quality_grades = [s.get('quality_grade', 'N/A') for s in signals]
    grade_counts = {}
    for grade in quality_grades:
        grade_counts[grade] = grade_counts.get(grade, 0) + 1
    
    print(f"   Quality Grade Distribution:")
    for grade, count in sorted(grade_counts.items()):
        print(f"      {grade}: {count} signals")

def show_sample_signal(signal, signal_type):
    """Show detailed analysis of a sample signal."""
    print(f"\n📋 Sample {signal_type} Signal Analysis:")
    print("-" * 45)
    
    # Basic signal info
    symbol = signal.get('symbol', 'Unknown')
    direction = signal.get('direction', 'Unknown')
    confidence = signal.get('confidence', 0)
    pattern = signal.get('pattern', 'Unknown')
    
    print(f"   Symbol: {symbol}")
    print(f"   Direction: {direction}")
    print(f"   Pattern: {pattern}")
    print(f"   Confidence: {confidence:.1f}%")
    
    # Enhanced analysis
    if 'enhanced_confidence' in signal:
        enhanced_conf = signal.get('enhanced_confidence', 0)
        boost = signal.get('confidence_boost', 0)
        quality_grade = signal.get('quality_grade', 'N/A')
        print(f"   Enhanced Confidence: {enhanced_conf:.1f}% ({boost:+.1f}%)")
        print(f"   Quality Grade: {quality_grade}")
    
    # Risk metrics
    entry = signal.get('entry_price', 0)
    sl = signal.get('stop_loss', 0)
    tp = signal.get('take_profit', 0)
    rr = signal.get('risk_reward', 0)
    
    print(f"   Entry: {entry:.5f}")
    print(f"   Stop Loss: {sl:.5f}")
    print(f"   Take Profit: {tp:.5f}")
    print(f"   Risk:Reward: {rr:.1f}")
    
    # Accuracy factors
    if 'accuracy_factors' in signal:
        factors = signal['accuracy_factors']
        print(f"   Accuracy Factors:")
        for factor, score in factors.items():
            print(f"      {factor}: {score:.1%}")
    
    # Filter quality
    if 'filter_quality' in signal:
        filter_quality = signal.get('filter_quality', 0)
        print(f"   Filter Quality: {filter_quality:.1f}/100")
    
    # Confluence
    confluence_factors = signal.get('confluence_factors', [])
    if confluence_factors:
        print(f"   Confluence Factors: {', '.join(confluence_factors)}")

def analyze_database_signals(config):
    """Analyze signals in the database for quality trends."""
    db = DatabaseManager(config.db_path)
    signals = db.get_signals()
    
    if not signals:
        print("   No signals in database")
        return
    
    # Recent signals analysis
    recent_signals = sorted(signals, key=lambda x: x.get('created_at', ''), reverse=True)[:20]
    
    day_recent = [s for s in recent_signals if s.get('signal_type') == 'DAY']
    scalp_recent = [s for s in recent_signals if s.get('signal_type') == 'SCALP']
    
    print(f"   Recent signals (last 20): {len(recent_signals)}")
    print(f"   Recent DAY signals: {len(day_recent)}")
    print(f"   Recent SCALP signals: {len(scalp_recent)}")
    
    if day_recent:
        day_conf_avg = np.mean([s.get('confidence', 0) for s in day_recent])
        day_rr_avg = np.mean([s.get('risk_reward', 0) for s in day_recent if s.get('risk_reward', 0) > 0])
        print(f"   Recent DAY avg confidence: {day_conf_avg:.1f}%")
        print(f"   Recent DAY avg R:R: {day_rr_avg:.1f}")
    
    if scalp_recent:
        scalp_conf_avg = np.mean([s.get('confidence', 0) for s in scalp_recent])
        scalp_rr_avg = np.mean([s.get('risk_reward', 0) for s in scalp_recent if s.get('risk_reward', 0) > 0])
        print(f"   Recent SCALP avg confidence: {scalp_conf_avg:.1f}%")
        print(f"   Recent SCALP avg R:R: {scalp_rr_avg:.1f}")

def generate_accuracy_recommendations():
    """Generate recommendations for further accuracy improvements."""
    print("\n💡 ACCURACY IMPROVEMENT RECOMMENDATIONS")
    print("=" * 50)
    
    recommendations = [
        "1. CONFLUENCE ENHANCEMENT:",
        "   • Add Fibonacci retracement levels",
        "   • Include institutional order blocks",
        "   • Add volume profile analysis",
        "",
        "2. TIMING OPTIMIZATION:",
        "   • Avoid low-liquidity sessions",
        "   • Focus on high-volatility periods",
        "   • Consider news event timing",
        "",
        "3. PATTERN VALIDATION:",
        "   • Require multi-timeframe confirmation",
        "   • Add pattern maturity checks",
        "   • Include breakout volume validation",
        "",
        "4. RISK MANAGEMENT:",
        "   • Dynamic stop-loss adjustment",
        "   • Correlation-based position sizing",
        "   • Maximum daily risk limits",
        "",
        "5. MACHINE LEARNING:",
        "   • Feature engineering from accuracy factors",
        "   • Model retraining on performance data",
        "   • Ensemble method implementation",
        "",
        "6. MARKET REGIME ADAPTATION:",
        "   • Trend vs range market detection",
        "   • Volatility regime classification",
        "   • Session-specific model weights"
    ]
    
    for recommendation in recommendations:
        print(f"   {recommendation}")

if __name__ == "__main__":
    test_accuracy_improvements()
    generate_accuracy_recommendations()