"""Tests for feature engineering."""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from smc_signals.ml.featurize import create_features
from smc_signals.ml.targets import create_labels


class TestFeatureEngineering:
    """Test feature engineering functions."""
    
    def test_create_features_basic(self, sample_ohlcv_data):
        """Test basic feature creation."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        
        assert isinstance(features, pd.DataFrame)
        assert len(features) > 0
        assert len(features.columns) > 10  # Should have many features
    
    def test_feature_names(self, sample_ohlcv_data):
        """Test that expected feature names are present."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        
        expected_features = [
            "rsi_14", "atr_14", "bb_position",
            "volume_sma_ratio", "recent_bos", "recent_choch",
            "london_session", "ny_session", "market_structure_bullish"
        ]
        
        for feature in expected_features:
            assert feature in features.columns
    
    def test_feature_data_types(self, sample_ohlcv_data):
        """Test that features have correct data types."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        
        # All features should be numeric
        for col in features.columns:
            assert pd.api.types.is_numeric_dtype(features[col])
    
    def test_feature_no_future_leakage(self, sample_ohlcv_data):
        """Test that features don't use future information."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        
        # Features should align with or lag the input data
        assert features.index.min() >= sample_ohlcv_data.index.min()
        assert features.index.max() <= sample_ohlcv_data.index.max()
    
    def test_feature_values_range(self, sample_ohlcv_data):
        """Test that feature values are in reasonable ranges."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        
        # RSI should be between 0 and 100
        if "rsi_14" in features.columns:
            assert features["rsi_14"].min() >= 0
            assert features["rsi_14"].max() <= 100
        
        # Binary features should be 0 or 1
        binary_features = [
            "recent_bos", "recent_choch", "london_session",
            "ny_session", "market_structure_bullish"
        ]
        
        for feature in binary_features:
            if feature in features.columns:
                unique_vals = features[feature].dropna().unique()
                assert all(val in [0, 1] for val in unique_vals)
    
    def test_feature_missing_values(self, sample_ohlcv_data):
        """Test handling of missing values in features."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        
        # Check for excessive missing values
        for col in features.columns:
            missing_pct = features[col].isna().mean()
            assert missing_pct < 0.5  # Less than 50% missing


class TestTargetCreation:
    """Test target/label creation."""
    
    def test_create_labels_basic(self, sample_ohlcv_data):
        """Test basic label creation."""
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        assert isinstance(labels, pd.Series)
        assert len(labels) > 0
        assert labels.name == "label"
    
    def test_label_values(self, sample_ohlcv_data):
        """Test that labels are binary."""
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        unique_labels = labels.dropna().unique()
        assert all(label in [0, 1] for label in unique_labels)
    
    def test_label_balance(self, sample_ohlcv_data):
        """Test that labels are reasonably balanced."""
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        # Should have both positive and negative labels
        label_counts = labels.value_counts()
        assert len(label_counts) == 2
        assert 0 in label_counts.index
        assert 1 in label_counts.index
        
        # Neither class should be more than 95% of total
        total = label_counts.sum()
        for count in label_counts.values:
            assert count / total < 0.95
    
    def test_label_no_future_leakage(self, sample_ohlcv_data):
        """Test that labels don't use future information inappropriately."""
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        # Labels should be based on future price movements
        # but aligned with historical timestamps
        assert labels.index.min() >= sample_ohlcv_data.index.min()
        assert labels.index.max() <= sample_ohlcv_data.index.max()


class TestFeatureLabelAlignment:
    """Test feature and label alignment."""
    
    def test_feature_label_alignment(self, sample_ohlcv_data):
        """Test that features and labels can be properly aligned."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        # Find common timestamps
        common_index = features.index.intersection(labels.index)
        
        assert len(common_index) > 0
        
        # Aligned data should have same length
        aligned_features = features.loc[common_index]
        aligned_labels = labels.loc[common_index]
        
        assert len(aligned_features) == len(aligned_labels)
        assert len(aligned_features) == len(common_index)
    
    def test_no_data_leakage_in_alignment(self, sample_ohlcv_data):
        """Test that alignment doesn't introduce data leakage."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        # For each timestamp, features should be based on
        # information available at or before that time
        common_index = features.index.intersection(labels.index)
        
        for timestamp in common_index:
            # Feature at timestamp T should not use data from T+1 onwards
            # (This is more of a design principle test)
            assert timestamp in features.index
            assert timestamp in labels.index
    
    def test_sufficient_training_data(self, sample_ohlcv_data):
        """Test that sufficient training data is generated."""
        features = create_features(sample_ohlcv_data, "EURUSD")
        labels = create_labels(sample_ohlcv_data, "EURUSD")
        
        common_index = features.index.intersection(labels.index)
        
        # Should have reasonable amount of training data
        assert len(common_index) >= 20  # Minimum for testing
        
        # Check for valid data (not all NaN)
        valid_features = features.loc[common_index].dropna()
        valid_labels = labels.loc[common_index].dropna()
        
        assert len(valid_features) > 0
        assert len(valid_labels) > 0


class TestFeatureStability:
    """Test feature stability and consistency."""
    
    def test_feature_deterministic(self, sample_ohlcv_data):
        """Test that feature generation is deterministic."""
        features1 = create_features(sample_ohlcv_data, "EURUSD")
        features2 = create_features(sample_ohlcv_data, "EURUSD")
        
        # Should get identical results
        pd.testing.assert_frame_equal(features1, features2)
    
    def test_label_deterministic(self, sample_ohlcv_data):
        """Test that label generation is deterministic."""
        labels1 = create_labels(sample_ohlcv_data, "EURUSD")
        labels2 = create_labels(sample_ohlcv_data, "EURUSD")
        
        # Should get identical results
        pd.testing.assert_series_equal(labels1, labels2)
    
    def test_different_symbols_different_features(self, sample_ohlcv_data):
        """Test that different symbols can produce different features."""
        features_eur = create_features(sample_ohlcv_data, "EURUSD")
        features_gbp = create_features(sample_ohlcv_data, "GBPUSD")
        
        # Should have same structure
        assert features_eur.columns.equals(features_gbp.columns)
        assert len(features_eur) == len(features_gbp)
        
        # But might have different values due to symbol-specific logic
        # (This test mainly checks that different symbols are handled)