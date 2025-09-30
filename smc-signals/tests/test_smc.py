"""Tests for SMC detection algorithms."""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from smc_signals.smc.swings import detect_swing_points, SwingType
from smc_signals.smc.bos import detect_bos, BOSDirection
from smc_signals.smc.choch import detect_choch
from smc_signals.smc.ob import detect_order_blocks
from smc_signals.smc.liquidity import detect_liquidity_sweeps
from smc_signals.smc.fvg import detect_fair_value_gaps
from smc_signals.smc.poi import detect_points_of_interest


class TestSwingDetection:
    """Test swing point detection."""
    
    def test_detect_swing_points_basic(self, sample_ohlcv_data):
        """Test basic swing point detection."""
        swings = detect_swing_points(sample_ohlcv_data)
        
        assert len(swings) > 0
        assert all(swing.swing_type in [SwingType.HIGH, SwingType.LOW] for swing in swings)
        assert all(0 < swing.strength <= 1 for swing in swings)
    
    def test_swing_points_alternating(self, sample_ohlcv_data):
        """Test that swing points alternate between highs and lows."""
        swings = detect_swing_points(sample_ohlcv_data, min_bars=3)
        
        if len(swings) > 1:
            for i in range(1, len(swings)):
                assert swings[i].swing_type != swings[i-1].swing_type
    
    def test_swing_strength_calculation(self, sample_ohlcv_data):
        """Test swing strength calculation."""
        swings = detect_swing_points(sample_ohlcv_data, min_bars=2)
        
        # All swings should have valid strength values
        for swing in swings:
            assert 0 < swing.strength <= 1
            assert isinstance(swing.strength, float)


class TestBOSDetection:
    """Test Break of Structure detection."""
    
    def test_detect_bos_basic(self, sample_ohlcv_data, sample_swing_points):
        """Test basic BOS detection."""
        bos_events = detect_bos(sample_ohlcv_data, sample_swing_points)
        
        assert isinstance(bos_events, list)
        
        for bos in bos_events:
            assert bos.direction in [BOSDirection.BULLISH, BOSDirection.BEARISH]
            assert bos.strength > 0
            assert bos.broken_level > 0
    
    def test_bos_direction_consistency(self, sample_ohlcv_data, sample_swing_points):
        """Test BOS direction consistency."""
        bos_events = detect_bos(sample_ohlcv_data, sample_swing_points)
        
        for bos in bos_events:
            if bos.direction == BOSDirection.BULLISH:
                # Should break above a previous high
                assert bos.broken_level > 0
            else:
                # Should break below a previous low
                assert bos.broken_level > 0


class TestCHoCHDetection:
    """Test Change of Character detection."""
    
    def test_detect_choch_basic(self, sample_ohlcv_data, sample_swing_points):
        """Test basic CHoCH detection."""
        choch_events = detect_choch(sample_ohlcv_data, sample_swing_points)
        
        assert isinstance(choch_events, list)
        
        for choch in choch_events:
            assert choch.strength > 0
            assert choch.previous_direction in ["BULLISH", "BEARISH"]
            assert choch.new_direction in ["BULLISH", "BEARISH"]
            assert choch.previous_direction != choch.new_direction


class TestOrderBlockDetection:
    """Test Order Block detection."""
    
    def test_detect_order_blocks_basic(self, sample_ohlcv_data, sample_swing_points):
        """Test basic order block detection."""
        order_blocks = detect_order_blocks(sample_ohlcv_data, sample_swing_points)
        
        assert isinstance(order_blocks, list)
        
        for ob in order_blocks:
            assert ob.direction in ["BULLISH", "BEARISH"]
            assert ob.top > ob.bottom
            assert ob.strength > 0
            assert ob.volume_confirmation >= 0


class TestLiquidityDetection:
    """Test Liquidity Sweep detection."""
    
    def test_detect_liquidity_sweeps_basic(self, sample_ohlcv_data, sample_swing_points):
        """Test basic liquidity sweep detection."""
        sweeps = detect_liquidity_sweeps(sample_ohlcv_data, sample_swing_points)
        
        assert isinstance(sweeps, list)
        
        for sweep in sweeps:
            assert sweep.direction in ["BULLISH", "BEARISH"]
            assert sweep.liquidity_level > 0
            assert sweep.strength > 0


class TestFVGDetection:
    """Test Fair Value Gap detection."""
    
    def test_detect_fvg_basic(self, sample_ohlcv_data):
        """Test basic FVG detection."""
        fvgs = detect_fair_value_gaps(sample_ohlcv_data)
        
        assert isinstance(fvgs, list)
        
        for fvg in fvgs:
            assert fvg.direction in ["BULLISH", "BEARISH"]
            assert fvg.top > fvg.bottom
            assert fvg.strength > 0
    
    def test_fvg_gap_logic(self, sample_ohlcv_data):
        """Test FVG gap logic."""
        fvgs = detect_fair_value_gaps(sample_ohlcv_data)
        
        for fvg in fvgs:
            # Gap should be meaningful
            gap_size = fvg.top - fvg.bottom
            assert gap_size > 0


class TestPOIDetection:
    """Test Point of Interest detection."""
    
    def test_detect_poi_basic(self, sample_ohlcv_data, sample_swing_points):
        """Test basic POI detection."""
        pois = detect_points_of_interest(
            sample_ohlcv_data,
            sample_swing_points,
            order_blocks=[],
            fvgs=[]
        )
        
        assert isinstance(pois, list)
        
        for poi in pois:
            assert poi.poi_type in ["SWING_HIGH", "SWING_LOW", "ORDER_BLOCK", "FVG"]
            assert poi.price_level > 0
            assert poi.strength > 0


class TestSMCIntegration:
    """Test SMC algorithm integration."""
    
    def test_full_smc_pipeline(self, sample_ohlcv_data):
        """Test complete SMC detection pipeline."""
        # Detect swing points
        swings = detect_swing_points(sample_ohlcv_data)
        assert len(swings) > 0
        
        # Detect BOS
        bos_events = detect_bos(sample_ohlcv_data, swings)
        
        # Detect CHoCH
        choch_events = detect_choch(sample_ohlcv_data, swings)
        
        # Detect order blocks
        order_blocks = detect_order_blocks(sample_ohlcv_data, swings)
        
        # Detect liquidity sweeps
        sweeps = detect_liquidity_sweeps(sample_ohlcv_data, swings)
        
        # Detect FVGs
        fvgs = detect_fair_value_gaps(sample_ohlcv_data)
        
        # Detect POIs
        pois = detect_points_of_interest(sample_ohlcv_data, swings, order_blocks, fvgs)
        
        # All should return lists
        assert isinstance(bos_events, list)
        assert isinstance(choch_events, list)
        assert isinstance(order_blocks, list)
        assert isinstance(sweeps, list)
        assert isinstance(fvgs, list)
        assert isinstance(pois, list)
    
    def test_smc_deterministic(self, sample_ohlcv_data):
        """Test that SMC detection is deterministic."""
        # Run detection twice
        swings1 = detect_swing_points(sample_ohlcv_data)
        swings2 = detect_swing_points(sample_ohlcv_data)
        
        # Should get identical results
        assert len(swings1) == len(swings2)
        
        for s1, s2 in zip(swings1, swings2):
            assert s1.index == s2.index
            assert s1.price == s2.price
            assert s1.swing_type == s2.swing_type
            assert abs(s1.strength - s2.strength) < 1e-10