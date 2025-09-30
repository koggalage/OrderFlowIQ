"""Tests for machine learning pipeline."""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import os

from smc_signals.ml.train import train_model, load_model_artifacts, get_latest_model_version
from smc_signals.ml.predict import predict_setups, filter_predictions_by_confidence


class TestModelTraining:
    """Test model training functionality."""
    
    def test_train_model_basic(self, sample_features, sample_labels):
        """Test basic model training."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            model_version = train_model(
                features=sample_features,
                labels=sample_labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=5,  # Reduced for speed
                test_size=0.3
            )
            
            assert isinstance(model_version, str)
            assert len(model_version) > 0
            
            # Check that model files were created
            model_dir = output_dir / model_version
            assert model_dir.exists()
            assert (model_dir / "model.joblib").exists()
            assert (model_dir / "calibrator.joblib").exists()
            assert (model_dir / "config.json").exists()
    
    def test_train_model_with_xgboost(self, sample_features, sample_labels):
        """Test model training with XGBoost."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            model_version = train_model(
                features=sample_features,
                labels=sample_labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="xgboost",
                n_trials=5,
                test_size=0.3
            )
            
            assert isinstance(model_version, str)
            assert len(model_version) > 0
    
    def test_model_validation_split(self, sample_features, sample_labels):
        """Test that model uses proper train/test split."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            # Create larger dataset for meaningful split
            features = pd.concat([sample_features] * 3, ignore_index=True)
            labels = pd.concat([sample_labels] * 3, ignore_index=True)
            
            model_version = train_model(
                features=features,
                labels=labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=3,
                test_size=0.2
            )
            
            assert model_version is not None
    
    def test_insufficient_data_handling(self):
        """Test handling of insufficient training data."""
        # Create tiny dataset
        features = pd.DataFrame({
            "feature1": [1, 2, 3],
            "feature2": [0.1, 0.2, 0.3]
        })
        labels = pd.Series([0, 1, 0])
        
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            with pytest.raises((ValueError, Exception)):
                train_model(
                    features=features,
                    labels=labels,
                    config={"test": True},
                    output_dir=output_dir,
                    model_type="lightgbm",
                    n_trials=2,
                    test_size=0.5
                )


class TestModelArtifacts:
    """Test model artifact loading and management."""
    
    def test_load_model_artifacts(self, sample_features, sample_labels):
        """Test loading model artifacts."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            # Train a model first
            model_version = train_model(
                features=sample_features,
                labels=sample_labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=3,
                test_size=0.3
            )
            
            # Load the artifacts
            model, calibrator, config = load_model_artifacts(
                model_version, output_dir
            )
            
            assert model is not None
            assert calibrator is not None
            assert isinstance(config, dict)
            assert "feature_columns" in config
    
    def test_get_latest_model_version(self, sample_features, sample_labels):
        """Test getting latest model version."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            # No models initially
            latest = get_latest_model_version(output_dir)
            assert latest is None
            
            # Train a model
            model_version = train_model(
                features=sample_features,
                labels=sample_labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=3,
                test_size=0.3
            )
            
            # Should find the model
            latest = get_latest_model_version(output_dir)
            assert latest == model_version


class TestModelPrediction:
    """Test model prediction functionality."""
    
    def test_predict_setups_basic(self, sample_features, sample_labels):
        """Test basic setup prediction."""
        # Create mock setup objects
        from smc_signals.smc.compose import SmcSetup
        from datetime import datetime
        
        setups = [
            SmcSetup(
                index=sample_features.index[0],
                symbol="EURUSD",
                direction="LONG",
                entry_price=1.1000,
                stop_loss=1.0950,
                take_profit=1.1100,
                risk_reward=2.0,
                setup_type="ORDER_BLOCK",
                confluence_score=0.8,
                setup_strength=0.7,
                session="LONDON",
                market_structure="BULLISH"
            )
        ]
        
        # Train model first
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            model_version = train_model(
                features=sample_features,
                labels=sample_labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=3,
                test_size=0.3
            )
            
            # Make predictions
            features_subset = sample_features.iloc[:1]
            
            # Mock the predict_setups function to use our temp model
            from smc_signals.ml.predict import prepare_features_for_prediction
            from smc_signals.ml.train import load_model_artifacts
            
            model, calibrator, config = load_model_artifacts(model_version, output_dir)
            
            X = prepare_features_for_prediction(features_subset, config["feature_columns"])
            
            # Test prediction pipeline components
            raw_probabilities = model.predict_proba(X)[:, 1]
            calibrated_probabilities = calibrator.predict_proba(X)[:, 1]
            
            assert len(raw_probabilities) == 1
            assert len(calibrated_probabilities) == 1
            assert 0 <= raw_probabilities[0] <= 1
            assert 0 <= calibrated_probabilities[0] <= 1
    
    def test_filter_predictions_by_confidence(self):
        """Test prediction filtering by confidence."""
        predictions = [
            {"confidence": 80.0, "symbol": "EURUSD"},
            {"confidence": 60.0, "symbol": "GBPUSD"},
            {"confidence": 90.0, "symbol": "USDJPY"},
            {"confidence": 50.0, "symbol": "AUDUSD"}
        ]
        
        filtered = filter_predictions_by_confidence(predictions, min_confidence=70.0)
        
        assert len(filtered) == 2
        assert all(pred["confidence"] >= 70.0 for pred in filtered)
        
        # Test edge cases
        filtered_all = filter_predictions_by_confidence(predictions, min_confidence=0.0)
        assert len(filtered_all) == 4
        
        filtered_none = filter_predictions_by_confidence(predictions, min_confidence=100.0)
        assert len(filtered_none) == 0


class TestMLPipeline:
    """Test complete ML pipeline."""
    
    def test_complete_ml_pipeline(self, sample_features, sample_labels):
        """Test the complete ML pipeline from training to prediction."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            # 1. Train model
            model_version = train_model(
                features=sample_features,
                labels=sample_labels,
                config={
                    "symbols": ["EURUSD"],
                    "test": True,
                    "feature_columns": sample_features.columns.tolist()
                },
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=3,
                test_size=0.3
            )
            
            assert model_version is not None
            
            # 2. Load model artifacts
            model, calibrator, config = load_model_artifacts(model_version, output_dir)
            
            assert model is not None
            assert calibrator is not None
            assert "feature_columns" in config
            
            # 3. Make predictions on new data
            from smc_signals.ml.predict import prepare_features_for_prediction
            
            test_features = sample_features.iloc[:3]
            X = prepare_features_for_prediction(test_features, config["feature_columns"])
            
            # Generate predictions
            raw_probs = model.predict_proba(X)[:, 1]
            cal_probs = calibrator.predict_proba(X)[:, 1]
            
            assert len(raw_probs) == 3
            assert len(cal_probs) == 3
            assert all(0 <= p <= 1 for p in raw_probs)
            assert all(0 <= p <= 1 for p in cal_probs)
    
    def test_model_cross_validation(self, sample_features, sample_labels):
        """Test that model training includes proper validation."""
        # Create larger dataset for meaningful CV
        features = pd.concat([sample_features] * 5, ignore_index=True)
        labels = pd.concat([sample_labels] * 5, ignore_index=True)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            model_version = train_model(
                features=features,
                labels=labels,
                config={"test": True},
                output_dir=output_dir,
                model_type="lightgbm",
                n_trials=3,
                test_size=0.2
            )
            
            # Check that metrics file exists
            model_dir = output_dir / model_version
            metrics_file = model_dir / "metrics.json"
            
            assert metrics_file.exists()
            
            # Load and check metrics
            import json
            with open(metrics_file) as f:
                metrics = json.load(f)
            
            expected_metrics = ["test_accuracy", "test_precision", "test_recall", "test_f1"]
            for metric in expected_metrics:
                assert metric in metrics
                assert isinstance(metrics[metric], (int, float))
                assert 0 <= metrics[metric] <= 1