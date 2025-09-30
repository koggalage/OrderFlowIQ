"""Backtesting framework for SMC signals."""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import pandas as pd
import numpy as np

from smc_signals.config import get_settings

# Get settings instance
settings = get_settings()
from smc_signals.data.fetch import load_ohlcv
from smc_signals.smc.compose import build_setups
from smc_signals.features.featurize import make_features
from smc_signals.features.targets import make_labels
from smc_signals.ml.train import train_model
from smc_signals.ml.predict import predict_setups, filter_predictions_by_confidence
from smc_signals.utils.logging import get_logger

logger = get_logger(__name__)


class BacktestResults:
    """Container for backtest results."""
    
    def __init__(self):
        self.trades: List[Dict] = []
        self.equity_curve: pd.Series = pd.Series(dtype=float)
        self.metrics: Dict = {}
        self.model_versions: List[str] = []
    
    def add_trade(self, trade: Dict):
        """Add a trade to results."""
        self.trades.append(trade)
    
    def calculate_metrics(self):
        """Calculate performance metrics."""
        if not self.trades:
            self.metrics = {"total_trades": 0}
            return
        
        df = pd.DataFrame(self.trades)
        
        # Basic metrics
        total_trades = len(df)
        winning_trades = len(df[df["pnl_pips"] > 0])
        losing_trades = len(df[df["pnl_pips"] < 0])
        
        win_rate = winning_trades / total_trades * 100 if total_trades > 0 else 0
        total_pips = df["pnl_pips"].sum()
        
        # Risk metrics
        if len(df) > 1:
            daily_returns = df.groupby(df["entry_time"].dt.date)["pnl_pips"].sum()
            sharpe_ratio = daily_returns.mean() / daily_returns.std() * np.sqrt(252) if daily_returns.std() > 0 else 0
            max_drawdown = self._calculate_max_drawdown(df)
        else:
            sharpe_ratio = 0
            max_drawdown = 0
        
        # Win/loss metrics
        winning_pips = df[df["pnl_pips"] > 0]["pnl_pips"].sum() if winning_trades > 0 else 0
        losing_pips = df[df["pnl_pips"] < 0]["pnl_pips"].sum() if losing_trades > 0 else 0
        
        avg_win = winning_pips / winning_trades if winning_trades > 0 else 0
        avg_loss = losing_pips / losing_trades if losing_trades > 0 else 0
        
        profit_factor = abs(winning_pips / losing_pips) if losing_pips != 0 else float('inf')
        
        self.metrics = {
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": win_rate,
            "total_pips": total_pips,
            "avg_win_pips": avg_win,
            "avg_loss_pips": avg_loss,
            "profit_factor": profit_factor,
            "sharpe_ratio": sharpe_ratio,
            "max_drawdown_pips": max_drawdown,
            "avg_confidence": df["confidence"].mean(),
            "avg_quality_score": df["quality_score"].mean() if "quality_score" in df.columns else 0
        }
    
    def _calculate_max_drawdown(self, df: pd.DataFrame) -> float:
        """Calculate maximum drawdown in pips."""
        df_sorted = df.sort_values("entry_time")
        cumulative_pnl = df_sorted["pnl_pips"].cumsum()
        
        peak = cumulative_pnl.expanding().max()
        drawdown = peak - cumulative_pnl
        
        return drawdown.max()


class WalkForwardBacktester:
    """Walk-forward backtesting framework."""
    
    def __init__(
        self,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        train_window_days: int = 365,
        test_window_days: int = 30,
        min_confidence: float = 65.0,
        rebalance_frequency_days: int = 30
    ):
        self.symbols = symbols
        self.start_date = start_date
        self.end_date = end_date
        self.train_window_days = train_window_days
        self.test_window_days = test_window_days
        self.min_confidence = min_confidence
        self.rebalance_frequency_days = rebalance_frequency_days
        
        self.results = BacktestResults()
    
    def run_backtest(self) -> BacktestResults:
        """Run walk-forward backtest."""
        logger.info(f"Starting walk-forward backtest from {self.start_date} to {self.end_date}")
        
        current_date = self.start_date + timedelta(days=self.train_window_days)
        
        while current_date < self.end_date:
            # Define windows
            train_start = current_date - timedelta(days=self.train_window_days)
            train_end = current_date
            test_start = current_date
            test_end = min(current_date + timedelta(days=self.test_window_days), self.end_date)
            
            logger.info(f"Processing period: {test_start.date()} to {test_end.date()}")
            
            try:
                # Train model on historical data
                model_version = self._train_model_for_period(train_start, train_end)
                
                if model_version:
                    self.results.model_versions.append(model_version)
                    
                    # Generate and evaluate signals for test period
                    self._evaluate_signals_for_period(test_start, test_end, model_version)
                
                else:
                    logger.warning(f"Failed to train model for period {train_start.date()} to {train_end.date()}")
            
            except Exception as e:
                logger.error(f"Error processing period {test_start.date()} to {test_end.date()}: {e}")
            
            # Move to next period
            current_date += timedelta(days=self.rebalance_frequency_days)
        
        # Calculate final metrics
        self.results.calculate_metrics()
        
        logger.info(f"Backtest completed. Total trades: {len(self.results.trades)}")
        
        return self.results
    
    def _train_model_for_period(self, start_date: datetime, end_date: datetime) -> Optional[str]:
        """Train model for a specific period."""
        try:
            # Fetch data for all symbols
            all_features = []
            all_labels = []
            
            for symbol in self.symbols:
                # Fetch data with extra buffer for indicators
                data = load_ohlcv(
                    symbol=symbol,
                    lookback_days=settings.data_lookback_days,
                    interval=settings.timeframe
                )
                
                if len(data) < 100:
                    continue
                
                # Filter to actual training period
                training_data = data[start_date:end_date]
                
                if len(training_data) < 50:
                    continue
                
                # Create features and labels
                features = make_features(data, symbol)
                labels = make_labels(training_data, symbol)
                
                # Align to training period
                period_features = features.loc[start_date:end_date]
                period_labels = labels.loc[start_date:end_date]
                
                # Find common index
                common_index = period_features.index.intersection(period_labels.index)
                
                if len(common_index) < 20:
                    continue
                
                all_features.append(period_features.loc[common_index])
                all_labels.append(period_labels.loc[common_index])
            
            if not all_features:
                return None
            
            # Combine all features and labels
            combined_features = pd.concat(all_features, ignore_index=True)
            combined_labels = pd.concat(all_labels, ignore_index=True)
            
            # Remove NaN values
            valid_mask = ~(combined_features.isna().any(axis=1) | combined_labels.isna())
            combined_features = combined_features[valid_mask]
            combined_labels = combined_labels[valid_mask]
            
            if len(combined_features) < 50:
                return None
            
            # Training configuration
            train_config = {
                "symbols": self.symbols,
                "train_start": start_date.isoformat(),
                "train_end": end_date.isoformat(),
                "model_type": "lightgbm",
                "backtest": True,
                "training_samples": len(combined_features),
                "positive_samples": int(combined_labels.sum()),
                "negative_samples": int((combined_labels == 0).sum())
            }
            
            # Train model
            model_version = train_model(
                features=combined_features,
                labels=combined_labels,
                config=train_config,
                output_dir=settings.models_path / "backtest",
                model_type="lightgbm",
                n_trials=20,  # Reduced for speed
                test_size=0.2
            )
            
            return model_version
        
        except Exception as e:
            logger.error(f"Training failed for period {start_date} to {end_date}: {e}")
            return None
    
    def _evaluate_signals_for_period(
        self,
        start_date: datetime,
        end_date: datetime,
        model_version: str
    ):
        """Evaluate signals for a test period."""
        try:
            for symbol in self.symbols:
                # Fetch data for the test period plus buffer
                data = load_ohlcv(
                    symbol=symbol,
                    lookback_days=settings.data_lookback_days,
                    interval=settings.timeframe
                )
                
                if len(data) < 50:
                    continue
                
                # Focus on test period for signal generation
                test_data = data[start_date:end_date]
                
                if len(test_data) < 10:
                    continue
                
                # Detect SMC setups
                setups = build_setups(test_data, symbol)
                
                if not setups:
                    continue
                
                # Create features
                features = make_features(data, symbol)
                
                # Get features for setups
                setup_features = []
                valid_setups = []
                
                for setup in setups:
                    if setup.index in features.index:
                        setup_features.append(features.loc[setup.index])
                        valid_setups.append(setup)
                
                if not valid_setups:
                    continue
                
                # Generate predictions
                features_df = pd.DataFrame(setup_features)
                
                try:
                    predictions = predict_setups(
                        setups=valid_setups,
                        features=features_df,
                        model_version=model_version
                    )
                    
                    # Filter by confidence
                    filtered_predictions = filter_predictions_by_confidence(
                        predictions,
                        min_confidence=self.min_confidence
                    )
                    
                    # Simulate trades
                    for pred in filtered_predictions:
                        trade_result = self._simulate_trade(pred, data)
                        if trade_result:
                            self.results.add_trade(trade_result)
                
                except Exception as e:
                    logger.warning(f"Prediction failed for {symbol} in period {start_date}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Signal evaluation failed for period {start_date} to {end_date}: {e}")
    
    def _simulate_trade(self, prediction: Dict, data: pd.DataFrame) -> Optional[Dict]:
        """Simulate a trade based on prediction."""
        try:
            setup_time = pd.to_datetime(prediction["setup_index"])
            entry_price = prediction["entry_price"]
            stop_loss = prediction["stop_loss"]
            take_profit = prediction["take_profit"]
            direction = prediction["direction"]
            
            # Find data after setup time
            future_data = data[data.index > setup_time].head(168)  # Up to 7 days
            
            if len(future_data) < 2:
                return None
            
            # Simulate trade execution
            entry_time = future_data.index[0]  # Next bar after signal
            actual_entry = future_data.iloc[0]["open"]  # Enter at open of next bar
            
            trade_result = {
                "symbol": prediction["symbol"],
                "direction": direction,
                "entry_time": entry_time,
                "entry_price": actual_entry,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
                "confidence": prediction["confidence"],
                "quality_score": prediction.get("quality_score", 0),
                "model_version": prediction["model_version"],
                "setup_time": setup_time
            }
            
            # Check for SL/TP hits
            for i, (timestamp, bar) in enumerate(future_data.iterrows()):
                if direction == "LONG":
                    # Check stop loss
                    if bar["low"] <= stop_loss:
                        trade_result.update({
                            "exit_time": timestamp,
                            "exit_price": stop_loss,
                            "exit_reason": "STOP_LOSS",
                            "pnl_pips": self._calculate_pips(actual_entry, stop_loss, direction, prediction["symbol"]),
                            "bars_held": i + 1
                        })
                        return trade_result
                    
                    # Check take profit
                    if bar["high"] >= take_profit:
                        trade_result.update({
                            "exit_time": timestamp,
                            "exit_price": take_profit,
                            "exit_reason": "TAKE_PROFIT",
                            "pnl_pips": self._calculate_pips(actual_entry, take_profit, direction, prediction["symbol"]),
                            "bars_held": i + 1
                        })
                        return trade_result
                
                else:  # SHORT
                    # Check stop loss
                    if bar["high"] >= stop_loss:
                        trade_result.update({
                            "exit_time": timestamp,
                            "exit_price": stop_loss,
                            "exit_reason": "STOP_LOSS",
                            "pnl_pips": self._calculate_pips(actual_entry, stop_loss, direction, prediction["symbol"]),
                            "bars_held": i + 1
                        })
                        return trade_result
                    
                    # Check take profit
                    if bar["low"] <= take_profit:
                        trade_result.update({
                            "exit_time": timestamp,
                            "exit_price": take_profit,
                            "exit_reason": "TAKE_PROFIT",
                            "pnl_pips": self._calculate_pips(actual_entry, take_profit, direction, prediction["symbol"]),
                            "bars_held": i + 1
                        })
                        return trade_result
            
            # Trade not closed within time window
            final_bar = future_data.iloc[-1]
            exit_price = final_bar["close"]
            
            trade_result.update({
                "exit_time": future_data.index[-1],
                "exit_price": exit_price,
                "exit_reason": "TIME_EXIT",
                "pnl_pips": self._calculate_pips(actual_entry, exit_price, direction, prediction["symbol"]),
                "bars_held": len(future_data)
            })
            
            return trade_result
        
        except Exception as e:
            logger.warning(f"Trade simulation failed: {e}")
            return None
    
    def _calculate_pips(self, entry: float, exit: float, direction: str, symbol: str) -> float:
        """Calculate pip value for a trade."""
        # Determine pip value based on symbol
        if "JPY" in symbol:
            pip_factor = 100  # JPY pairs
        else:
            pip_factor = 10000  # Major pairs
        
        if direction == "LONG":
            pips = (exit - entry) * pip_factor
        else:
            pips = (entry - exit) * pip_factor
        
        return pips


def run_simple_backtest(
    symbols: List[str],
    days_back: int = 90,
    min_confidence: float = 65.0
) -> BacktestResults:
    """Run a simple backtest using existing model."""
    logger.info(f"Running simple backtest for {days_back} days")
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    results = BacktestResults()
    
    for symbol in symbols:
        try:
            # Fetch data
            data = load_ohlcv(
                symbol=symbol,
                lookback_days=settings.data_lookback_days,
                interval=settings.timeframe
            )
            
            if len(data) < 100:
                continue
            
            # Focus on backtest period
            test_data = data[start_date:end_date]
            
            # Detect setups
            setups = build_setups(test_data, symbol)
            
            if not setups:
                continue
            
            # Create features
            features = make_features(data, symbol)
            
            # Get features for setups
            setup_features = []
            valid_setups = []
            
            for setup in setups:
                if setup.index in features.index:
                    setup_features.append(features.loc[setup.index])
                    valid_setups.append(setup)
            
            if not valid_setups:
                continue
            
            # Generate predictions using latest model
            features_df = pd.DataFrame(setup_features)
            
            predictions = predict_setups(
                setups=valid_setups,
                features=features_df
            )
            
            # Filter by confidence
            filtered_predictions = filter_predictions_by_confidence(
                predictions,
                min_confidence=min_confidence
            )
            
            # Simulate trades
            backtester = WalkForwardBacktester([], start_date, end_date)
            
            for pred in filtered_predictions:
                trade_result = backtester._simulate_trade(pred, data)
                if trade_result:
                    results.add_trade(trade_result)
        
        except Exception as e:
            logger.error(f"Backtest failed for {symbol}: {e}")
            continue
    
    results.calculate_metrics()
    
    return results