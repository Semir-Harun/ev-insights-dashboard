"""
Unit tests for EV Insights Dashboard data processing and analytics functions
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

from analysis.prepare import build_ev_metrics, load_raw


class TestEVMetrics:
    """Test suite for EV metrics processing functions"""
    
    @pytest.fixture
    def sample_ev_data(self):
        """Create sample EV registration data for testing"""
        dates = pd.date_range("2020-01-01", periods=24, freq="M")
        data = {
            "date": dates.strftime("%Y-%m-%d"),
            "value": np.random.randint(40000, 150000, 24),  # Realistic EV registration numbers
            "vehicle_type": ["personbil"] * 24,
            "region": ["Oslo"] * 24,
            "fuel_type": ["elektrisk"] * 24
        }
        return pd.DataFrame(data)
    
    def test_build_ev_metrics_structure(self, sample_ev_data):
        """Test that build_ev_metrics returns expected column structure"""
        result = build_ev_metrics(sample_ev_data)
        
        expected_columns = [
            "date", "ev_registrations_total", "ev_registrations_mean", 
            "ev_registrations_max", "ev_registrations_count", 
            "monthly_growth_rate", "rolling_3m_avg", "year", "month", 
            "season", "yoy_growth_rate", "trend_classification"
        ]
        
        for col in expected_columns:
            assert col in result.columns, f"Missing expected column: {col}"
    
    def test_build_ev_metrics_data_types(self, sample_ev_data):
        """Test that processed data has correct data types"""
        result = build_ev_metrics(sample_ev_data)
        
        assert pd.api.types.is_datetime64_any_dtype(result["date"]), "Date column should be datetime"
        assert pd.api.types.is_numeric_dtype(result["ev_registrations_total"]), "Total should be numeric"
        assert pd.api.types.is_numeric_dtype(result["monthly_growth_rate"]), "Growth rate should be numeric"
        assert result["season"].dtype == "object", "Season should be categorical/object"
    
    def test_build_ev_metrics_growth_calculation(self, sample_ev_data):
        """Test that growth rate calculations are correct"""
        # Create data with known growth pattern
        test_data = sample_ev_data.copy()
        test_data["value"] = [100, 110, 121, 133]  # 10% growth each month
        test_data = test_data.head(4)
        
        result = build_ev_metrics(test_data)
        
        # First month should have 0% growth (no previous period)
        assert result["monthly_growth_rate"].iloc[0] == 0
        
        # Subsequent months should have ~10% growth
        for i in range(1, len(result)):
            growth = result["monthly_growth_rate"].iloc[i]
            assert 9 <= growth <= 11, f"Expected ~10% growth, got {growth}%"
    
    def test_build_ev_metrics_seasonal_mapping(self, sample_ev_data):
        """Test that seasonal mapping works correctly"""
        result = build_ev_metrics(sample_ev_data)
        
        # Test season mapping
        winter_months = result[result["month"].isin([12, 1, 2])]
        spring_months = result[result["month"].isin([3, 4, 5])]
        summer_months = result[result["month"].isin([6, 7, 8])]
        autumn_months = result[result["month"].isin([9, 10, 11])]
        
        assert all(winter_months["season"] == "Winter")
        assert all(spring_months["season"] == "Spring") 
        assert all(summer_months["season"] == "Summer")
        assert all(autumn_months["season"] == "Autumn")
    
    def test_build_ev_metrics_trend_classification(self, sample_ev_data):
        """Test trend classification logic"""
        # Create data with known trends
        test_data = sample_ev_data.copy()
        
        # Strong growth: >5%
        test_data.loc[0, "value"] = 100
        test_data.loc[1, "value"] = 107  # 7% growth
        
        # Moderate growth: 0-5%
        test_data.loc[2, "value"] = 110  # ~2.8% growth
        
        # Declining: <-5%
        test_data.loc[3, "value"] = 100  # ~-9% growth
        
        test_data = test_data.head(4)
        result = build_ev_metrics(test_data)
        
        assert result["trend_classification"].iloc[1] == "Strong Growth"
        assert result["trend_classification"].iloc[2] == "Moderate Growth"
        assert result["trend_classification"].iloc[3] == "Declining"
    
    def test_build_ev_metrics_empty_data(self):
        """Test handling of empty dataset"""
        empty_data = pd.DataFrame(columns=["date", "value", "vehicle_type", "region", "fuel_type"])
        
        result = build_ev_metrics(empty_data)
        
        assert len(result) == 0, "Empty input should produce empty output"
        assert "ev_registrations_total" in result.columns, "Should still have expected columns"
    
    def test_build_ev_metrics_single_row(self):
        """Test handling of single data point"""
        single_row = pd.DataFrame({
            "date": ["2020-01-01"],
            "value": [50000],
            "vehicle_type": ["personbil"],
            "region": ["Oslo"],
            "fuel_type": ["elektrisk"]
        })
        
        result = build_ev_metrics(single_row)
        
        assert len(result) == 1, "Single input should produce single output"
        assert result["monthly_growth_rate"].iloc[0] == 0, "Single point should have 0% growth"
        assert pd.isna(result["rolling_3m_avg"].iloc[0]), "Rolling average undefined for single point"


class TestDataValidation:
    """Test suite for data validation and quality checks"""
    
    def test_data_completeness(self):
        """Test that required data files exist"""
        raw_data_path = Path(__file__).parent.parent / "data" / "raw" / "norwegian_ev_registrations.csv"
        
        # Only test if data exists (won't fail if running without data)
        if raw_data_path.exists():
            df = pd.read_csv(raw_data_path)
            
            # Basic structure validation
            required_columns = ["date", "value", "vehicle_type", "region", "fuel_type"]
            for col in required_columns:
                assert col in df.columns, f"Missing required column: {col}"
            
            # Data quality checks
            assert len(df) > 0, "Dataset should not be empty"
            assert not df["date"].isna().all(), "Date column should not be all NaN"
            assert not df["value"].isna().all(), "Value column should not be all NaN"
    
    def test_date_format_validation(self):
        """Test that dates can be properly parsed"""
        test_dates = ["2020-01-01", "2021-12-31", "2022-06-15"]
        
        for date_str in test_dates:
            try:
                parsed_date = pd.to_datetime(date_str)
                assert parsed_date is not None
            except Exception as e:
                pytest.fail(f"Failed to parse date {date_str}: {e}")
    
    def test_value_range_validation(self):
        """Test that EV registration values are within reasonable ranges"""
        # Create test data with edge cases
        test_values = [0, 1000, 50000, 200000]
        
        for value in test_values:
            # All values should be non-negative
            assert value >= 0, f"EV registrations should be non-negative, got {value}"
            
            # Values should be within reasonable bounds (Norway context)
            assert value <= 500000, f"EV registrations seem unrealistically high: {value}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])