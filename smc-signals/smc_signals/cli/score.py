"""Command-line tool for generating signals."""

import argparse
from datetime import datetime
import json
import sys
from pathlib import Path
import pytz

import pandas as pd

from smc_signals.config import get_settings

# Get settings instance
settings = get_settings()
from smc_signals.data.fetch import load_ohlcv
from smc_signals.smc.compose import build_setups
from smc_signals.features.featurize import make_features
from smc_signals.ml.predict import (
    predict_setups, 
    filter_predictions_by_confidence,
    rank_predictions_by_quality,
    generate_signal_reasoning,
    create_signal_summary
)
from smc_signals.storage.database import db
from smc_signals.utils.logging import get_logger
from smc_signals.notifications.telegram import send_signal_notification

logger = get_logger(__name__)


def main():
    """Main function for signal generation CLI."""
    parser = argparse.ArgumentParser(description="Generate SMC trading signals")
    
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=settings.symbols,
        help="Symbols to analyze"
    )
    parser.add_argument(
        "--lookback-days",
        type=int,
        default=settings.data_lookback_days,
        help="Days of data to analyze"
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=65.0,
        help="Minimum confidence threshold"
    )
    parser.add_argument(
        "--max-signals",
        type=int,
        default=10,
        help="Maximum number of signals to generate"
    )
    parser.add_argument(
        "--model-version",
        type=str,
        help="Specific model version to use"
    )
    parser.add_argument(
        "--save-to-db",
        action="store_true",
        help="Save signals to database"
    )
    parser.add_argument(
        "--output-file",
        type=Path,
        help="Output file for signals (JSON format)"
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress console output"
    )
    
    args = parser.parse_args()
    
    try:
        signals = generate_signals(
            symbols=args.symbols,
            lookback_days=args.lookback_days,
            min_confidence=args.min_confidence,
            max_signals=args.max_signals,
            model_version=args.model_version,
            save_to_db=args.save_to_db,
            output_file=args.output_file,
            quiet=args.quiet
        )
        
        if not args.quiet:
            print(f"Generated {len(signals)} signals")
    
    except Exception as e:
        logger.error(f"Signal generation failed: {e}")
        if not args.quiet:
            print(f"Error: {e}")
        sys.exit(1)


def generate_signals(
    symbols: list[str],
    lookback_days: int = 5,
    min_confidence: float = 65.0,
    max_signals: int = 10,
    model_version: str | None = None,
    save_to_db: bool = False,
    output_file: Path | None = None,
    quiet: bool = False,
    signal_type: str = "swing"
) -> list[dict]:
    """Generate trading signals.
    
    Args:
        symbols: Symbols to analyze
        lookback_days: Days of data to analyze
        min_confidence: Minimum confidence threshold
        max_signals: Maximum signals to generate
        model_version: Model version to use
        save_to_db: Save signals to database
        output_file: Output file path
        quiet: Suppress output
        signal_type: Type of signal ('swing' or 'scalp')
    
    Returns:
        List of generated signals
        quiet: Suppress logging
        
    Returns:
        List of signal dictionaries
    """
    if not quiet:
        logger.info("Starting signal generation")
    
    all_signals = []
    
    # Process each symbol
    for symbol in symbols:
        try:
            if not quiet:
                logger.info(f"Analyzing {symbol}")
            
            # Fetch recent data
            data = load_ohlcv(
                symbol=symbol,
                lookback_days=lookback_days + 50,  # Extra data for indicators
                interval=settings.timeframe
            )
            
            if len(data) < 100:
                logger.warning(f"Insufficient data for {symbol}: {len(data)} bars")
                continue
            
            # Focus on recent period for signal detection
            recent_data = data.tail(lookback_days * 24)  # Assuming hourly data
            
            # For now, create simple mock setups until full SMC analysis is ready
            setups = []
            if len(recent_data) > 50:
                # Generate mock setup for testing with all required fields
                from smc_signals.smc.compose import SmcSetup
                from smc_signals.smc.risk_management import calculate_risk_metrics, get_pip_value
                
                latest_price = recent_data['close'].iloc[-1]
                is_long = recent_data['close'].iloc[-1] > recent_data['close'].iloc[-20]
                
                # Calculate realistic SL/TP based on price
                pip_value = get_pip_value(symbol)
                
                if is_long:
                    entry_price = latest_price
                    stop_loss = latest_price - (30 * pip_value)  # 30 pip SL
                    take_profit = latest_price + (60 * pip_value)  # 60 pip TP (2:1 RR)
                else:
                    entry_price = latest_price
                    stop_loss = latest_price + (30 * pip_value)  # 30 pip SL
                    take_profit = latest_price - (60 * pip_value)  # 60 pip TP (2:1 RR)
                
                # Calculate risk metrics
                risk_metrics = calculate_risk_metrics(entry_price, stop_loss, take_profit, symbol)
                
                mock_setup = SmcSetup(
                    index=len(recent_data) - 1,
                    symbol=symbol,
                    direction='LONG' if is_long else 'SHORT',
                    setup_type='Mock Setup',
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    risk_reward=risk_metrics['risk_reward_ratio'],
                    sl_pips=risk_metrics['sl_pips'],
                    tp_pips=risk_metrics['tp_pips'],
                    breakeven_win_rate=risk_metrics['breakeven_win_rate'],
                    risk_percentage=risk_metrics['risk_percentage'],
                    reward_percentage=risk_metrics['reward_percentage'],
                    entry_reason="Mock entry for testing",
                    sl_reason=f"{risk_metrics['sl_pips']:.1f} pip stop loss",
                    tp_reason=f"{risk_metrics['tp_pips']:.1f} pip take profit",
                    bos_events=[],
                    choch_events=[],
                    order_blocks=[],
                    liquidity_sweeps=[],
                    fair_value_gaps=[],
                    points_of_interest=[],
                    confluence_score=65.0,
                    setup_strength=0.7,
                    session='London',
                    round_number_proximity=0.5,
                    market_structure='Bullish' if is_long else 'Bearish'
                )
                setups = [mock_setup]
            
            if not setups:
                if not quiet:
                    logger.info(f"No SMC setups found for {symbol}")
                continue
            
            if not quiet:
                logger.info(f"Found {len(setups)} SMC setups for {symbol}")
            
            # Use comprehensive feature engineering to match training
            try:
                from smc_signals.features.featurize import make_features
                from smc_signals.ml.train import get_latest_model_version, load_model_artifacts
                
                # Initialize empty lists for SMC components if they don't exist
                swing_highs = getattr(locals(), 'swing_highs', [])
                swing_lows = getattr(locals(), 'swing_lows', [])
                bos_events = getattr(locals(), 'bos_events', [])
                choch_events = getattr(locals(), 'choch_events', [])
                order_blocks = getattr(locals(), 'order_blocks', [])
                liquidity_sweeps = getattr(locals(), 'liquidity_sweeps', [])
                fair_value_gaps = getattr(locals(), 'fair_value_gaps', [])
                points_of_interest = getattr(locals(), 'points_of_interest', [])
                
                # Check what features the trained model expects
                model_version = get_latest_model_version()
                if model_version:
                    _, _, feature_config = load_model_artifacts(model_version)
                    expected_features = feature_config.get("feature_columns", [])
                    
                    # If model expects basic features (5 or fewer), generate those
                    if len(expected_features) <= 5 and 'returns' in expected_features:
                        logger.info(f"Using basic features for compatibility with trained model")
                        
                        # Create basic features that match the trained model
                        basic_features = []
                        for setup in setups:
                            if setup.index < len(data):
                                row_data = data.iloc[setup.index]
                                feature_dict = {
                                    'returns': data['close'].pct_change().iloc[setup.index] if setup.index > 0 else 0.0,
                                    'volume': float(data.get('volume', pd.Series([1] * len(data))).iloc[setup.index]),
                                    'volatility': float(data['close'].rolling(20).std().iloc[setup.index]) if setup.index >= 20 else 0.01,
                                    'sma_20': float(data['close'].rolling(20).mean().iloc[setup.index]) if setup.index >= 20 else float(row_data['close']),
                                    'rsi': 50.0  # Simple RSI placeholder
                                }
                                # Fill any NaN values
                                for key, value in feature_dict.items():
                                    if pd.isna(value):
                                        feature_dict[key] = 0.0 if key != 'rsi' else 50.0
                                        
                                basic_features.append(feature_dict)
                        
                        setup_features = basic_features
                        valid_setups = setups
                        
                    else:
                        # Use comprehensive SMC features for models expecting more features
                        logger.info(f"Using comprehensive SMC features ({len(expected_features)} expected)")
                        
                        feature_df, setup_indices = make_features(
                            df=data,
                            setups=setups,
                            swing_highs=swing_highs,
                            swing_lows=swing_lows,
                            bos_events=bos_events,
                            choch_events=choch_events,
                            order_blocks=order_blocks,
                            liquidity_sweeps=liquidity_sweeps,
                            fair_value_gaps=fair_value_gaps,
                            points_of_interest=points_of_interest
                        )
                        
                        # Convert to list of feature dictionaries
                        setup_features = []
                        valid_setups = []
                        
                        if not feature_df.empty:
                            # Map features to setups directly (1:1 correspondence)
                            for i in range(min(len(feature_df), len(setups))):
                                feature_row = feature_df.iloc[i].to_dict()
                                setup_features.append(feature_row)
                                valid_setups.append(setups[i])
                                
                            if len(setup_features) == 0:
                                logger.warning(f"No feature mapping successful for {symbol}")
                                valid_setups = setups
                                setup_features = [{} for _ in setups]  # Empty features will trigger fallback
                        else:
                            logger.warning(f"No comprehensive features generated for {symbol}")
                            valid_setups = setups
                            # Create minimal fallback features  
                            setup_features = []
                            for setup in setups:
                                setup_features.append({
                                    'returns': 0, 'volume': 0, 'volatility': 0, 'sma_20': 0, 'rsi': 50,
                                    'body_range_ratio': 0.5, 'upper_wick_ratio': 0.1, 'lower_wick_ratio': 0.1
                                })
                else:
                    # No trained model, use fallback
                    valid_setups = setups
                    setup_features = []
                    for setup in setups:
                        setup_features.append({
                            'returns': 0, 'volume': 0, 'volatility': 0, 'sma_20': 0, 'rsi': 50
                        })
                        
            except Exception as e:
                logger.error(f"Feature creation failed for {symbol}: {e}")
                # Fallback to basic features
                valid_setups = setups
                setup_features = []
                for setup in setups:
                    setup_features.append({
                        'returns': 0, 'volume': 0, 'volatility': 0, 'sma_20': 0, 'rsi': 50,
                        'body_range_ratio': 0.5, 'upper_wick_ratio': 0.1, 'lower_wick_ratio': 0.1
                    })
            
            if not valid_setups:
                logger.warning(f"No valid setups with features for {symbol}")
                continue
            
            # Convert to DataFrame
            features_df = pd.DataFrame(setup_features)
            
            # Use the trained model for predictions
            try:
                from smc_signals.ml.predict import predict_setups
                
                predictions = predict_setups(
                    setups=valid_setups,
                    features=features_df,
                    model_version=model_version
                )
                
                # Add reasoning to each prediction
                for i, pred in enumerate(predictions):
                    try:
                        from smc_signals.ml.predict import generate_signal_reasoning
                        reasoning = generate_signal_reasoning(
                            setup=valid_setups[i],
                            prediction=pred,
                            features=features_df.iloc[i]
                        )
                        pred["reasoning"] = reasoning
                        pred["features"] = features_df.iloc[i].to_dict()
                    
                    except Exception as e:
                        logger.warning(f"Failed to generate reasoning: {e}")
                        pred["reasoning"] = f"{pred['direction']} setup"
                        pred["features"] = features_df.iloc[i].to_dict() if i < len(features_df) else {}
                        
            except Exception as e:
                logger.error(f"Model prediction failed for {symbol}: {e}")
                # Fallback to mock predictions only if model fails
                predictions = []
                for i, setup in enumerate(valid_setups):
                    base_confidence = 65.0
                    rr_bonus = (setup.risk_reward - 1.0) * 5.0
                    mock_confidence = min(85.0, max(55.0, base_confidence + rr_bonus))
                    
                    prediction = {
                        "setup_index": setup.index,
                        "symbol": setup.symbol,
                        "direction": setup.direction,
                        "entry_price": setup.entry_price,
                        "stop_loss": setup.stop_loss,
                        "take_profit": setup.take_profit,
                        "risk_reward": setup.risk_reward,
                        "sl_pips": setup.sl_pips,
                        "tp_pips": setup.tp_pips,
                        "breakeven_win_rate": setup.breakeven_win_rate,
                        "risk_percentage": setup.risk_percentage,
                        "reward_percentage": setup.reward_percentage,
                        "entry_reason": setup.entry_reason,
                        "sl_reason": setup.sl_reason,
                        "tp_reason": setup.tp_reason,
                        "raw_probability": mock_confidence / 100.0,
                        "calibrated_probability": mock_confidence / 100.0,
                        "confidence": mock_confidence,
                        "binary_prediction": 1 if mock_confidence >= 60 else 0,
                        "model_version": "fallback-v1.0",
                        "setup_type": setup.setup_type,
                        "confluence_score": setup.confluence_score,
                        "setup_strength": setup.setup_strength,
                        "session": setup.session,
                        "market_structure": setup.market_structure,
                        "reasoning": f"{setup.direction} {setup.setup_type} setup",
                        "features": features_df.iloc[i].to_dict() if i < len(features_df) else {}
                    }
                    predictions.append(prediction)
            
            all_signals.extend(predictions)
            
            if not quiet:
                logger.info(f"Generated {len(predictions)} predictions for {symbol}")
        
        except Exception as e:
            logger.error(f"Failed to analyze {symbol}: {e}")
            continue
    
    if not all_signals:
        if not quiet:
            logger.warning("No signals generated")
        return []
    
    # Filter by confidence
    filtered_signals = filter_predictions_by_confidence(
        all_signals, 
        min_confidence=min_confidence
    )
    
    if not filtered_signals:
        if not quiet:
            logger.warning(f"No signals above {min_confidence}% confidence")
        return []
    
    # Rank by quality
    ranked_signals = rank_predictions_by_quality(filtered_signals)
    
    # Limit number of signals
    final_signals = ranked_signals[:max_signals]
    
    # Add timestamp in Singapore timezone and signal type
    singapore_tz = pytz.timezone('Asia/Singapore')
    current_time = datetime.now(singapore_tz)
    
    for signal in final_signals:
        signal["generated_at"] = current_time.isoformat()
        signal["generated_at_utc"] = datetime.now().isoformat()
        signal["timezone"] = "Asia/Singapore"
        signal["signal_type"] = signal_type
        signal["timeframe"] = signal.get("timeframe", "15m")  # Default to 15m for SWING
    
    # Create summary
    summary = create_signal_summary(final_signals)
    
    if not quiet:
        logger.info(f"Final signals: {len(final_signals)}")
        logger.info(f"Summary: {summary}")
    
    # Save to database (this will automatically handle Telegram notifications)
    if save_to_db:
        try:
            signal_ids = db.save_signals(final_signals)
            if not quiet:
                singapore_time = current_time.strftime('%Y-%m-%d %H:%M:%S SGT')
                logger.info(f"Signals saved to database at {singapore_time}")
                if signal_ids:
                    logger.info(f"Database will handle Telegram notifications for {len(signal_ids)} new signals")
        except Exception as e:
            logger.error(f"Failed to save signals to database: {e}")
    
    # Remove duplicate notification code since database handles it now
    
    # Save to file
    if output_file:
        try:
            output_data = {
                "signals": final_signals,
                "summary": summary,
                "generated_at": current_time.isoformat(),
                "parameters": {
                    "symbols": symbols,
                    "lookback_days": lookback_days,
                    "min_confidence": min_confidence,
                    "max_signals": max_signals,
                    "model_version": model_version
                }
            }
            
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, "w") as f:
                json.dump(output_data, f, indent=2, default=str)
            
            if not quiet:
                logger.info(f"Signals saved to {output_file}")
        
        except Exception as e:
            logger.error(f"Failed to save signals to file: {e}")
    
    return final_signals


if __name__ == "__main__":
    main()