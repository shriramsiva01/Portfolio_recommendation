# ============================================================
# tests/test_portfolio_engine.py — Unit Tests for Portfolio Engine
# ============================================================
# Tests the portfolio recommendation engine.
#
# Run with: pytest tests/test_portfolio_engine.py -v
# ============================================================

import pytest                                                   # Test framework
from backend.services.portfolio_engine import (                 # Functions to test
    select_assets_for_class,
    calculate_portfolio_metrics,
    ALLOCATION_TEMPLATES,
    ASSET_UNIVERSE,
)


class TestSelectAssetsForClass:
    """Tests for the select_assets_for_class function."""

    def test_selects_correct_number_of_assets(self):
        """Should return at most max_assets number of assets."""
        result = select_assets_for_class("equity_large_cap", 30.0, max_assets=2)

        assert len(result) <= 2, f"Expected at most 2 assets, got {len(result)}"

    def test_distributes_weight_equally(self):
        """Weight should be distributed equally among selected assets."""
        result = select_assets_for_class("equity_large_cap", 30.0, max_assets=2)

        # Each asset should get 15% (30 / 2)
        for asset in result:
            assert asset["weight"] == 15.0, f"Expected 15.0, got {asset['weight']}"

    def test_total_weight_matches_target(self):
        """Total weight of selected assets should equal target weight."""
        target = 30.0
        result = select_assets_for_class("equity_large_cap", target, max_assets=2)

        total_weight = sum(a["weight"] for a in result)
        assert abs(total_weight - target) < 0.5, f"Expected ~{target}, got {total_weight}"

    def test_unknown_asset_class(self):
        """Unknown asset class should return empty list."""
        result = select_assets_for_class("unknown_class", 20.0)

        assert result == [], f"Expected empty list, got {result}"

    def test_asset_has_required_fields(self):
        """Each selected asset should have ticker, asset_class, weight."""
        result = select_assets_for_class("bond", 20.0, max_assets=1)

        if result:
            asset = result[0]
            assert "ticker" in asset
            assert "asset_class" in asset
            assert "weight" in asset
            assert "expected_return" in asset
            assert "volatility" in asset


class TestCalculatePortfolioMetrics:
    """Tests for the calculate_portfolio_metrics function."""

    def test_returns_tuple(self):
        """Should return a tuple of (expected_return, risk)."""
        allocations = [
            {"weight": 50.0, "expected_return": 0.10, "volatility": 0.20},
            {"weight": 50.0, "expected_return": 0.05, "volatility": 0.10},
        ]

        result = calculate_portfolio_metrics(allocations)

        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_weighted_average_return(self):
        """Expected return should be the weighted average."""
        allocations = [
            {"weight": 100.0, "expected_return": 0.10, "volatility": 0.20},
        ]

        expected_return, _ = calculate_portfolio_metrics(allocations)

        # 100% weight * 10% return = 10%
        assert expected_return == 10.0, f"Expected 10.0, got {expected_return}"

    def test_empty_allocations(self):
        """Empty allocations should return zeros."""
        expected_return, risk = calculate_portfolio_metrics([])

        assert expected_return == 0.0
        assert risk == 0.0


class TestAllocationTemplates:
    """Tests for allocation template configuration."""

    def test_all_risk_levels_have_templates(self):
        """Templates should exist for low, medium, and high risk levels."""
        assert "low" in ALLOCATION_TEMPLATES
        assert "medium" in ALLOCATION_TEMPLATES
        assert "high" in ALLOCATION_TEMPLATES

    def test_template_weights_sum_to_100(self):
        """Each template's asset class weights should sum to 100%."""
        for level, template in ALLOCATION_TEMPLATES.items():
            total_weight = sum(template["allocations"].values())
            assert total_weight == 100, f"{level} template sums to {total_weight}, expected 100"

    def test_templates_have_names(self):
        """Each template should have a portfolio name."""
        for level, template in ALLOCATION_TEMPLATES.items():
            assert "name" in template, f"{level} template missing 'name'"
            assert len(template["name"]) > 0, f"{level} template has empty name"


class TestAssetUniverse:
    """Tests for the asset universe configuration."""

    def test_all_asset_classes_have_assets(self):
        """Each asset class should have at least one asset."""
        for asset_class, assets in ASSET_UNIVERSE.items():
            assert len(assets) > 0, f"{asset_class} has no assets"

    def test_asset_data_format(self):
        """Each asset should be a tuple of (ticker, name, return, volatility)."""
        for asset_class, assets in ASSET_UNIVERSE.items():
            for asset in assets:
                assert len(asset) == 4, f"Asset {asset} should have 4 elements"
                ticker, name, ret, vol = asset
                assert isinstance(ticker, str), f"Ticker should be string: {ticker}"
                assert isinstance(ret, float), f"Return should be float: {ret}"
                assert isinstance(vol, float), f"Volatility should be float: {vol}"
