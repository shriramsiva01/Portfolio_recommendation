# ============================================================
# tests/test_portfolio_scorer.py — Tests for Portfolio Scoring Engine
# ============================================================
# Tests the ml/portfolio_scorer.py module to verify:
#   1. Score calculations are in the 0-100 range
#   2. Letter grades map correctly
#   3. Diversification scoring works
#   4. Concentration scoring works
#   5. Risk-return scoring works
#   6. Strengths/weaknesses are identified correctly
# ============================================================

import pytest                                      # Test framework
from ml.portfolio_scorer import (                 # Module under test
    score_portfolio,
    _score_diversification,
    _score_risk_return,
    _score_concentration,
    _score_balance,
    _score_size,
    _score_to_grade,
)


# ============================================================
# Sample test data — reusable portfolio allocations
# ============================================================

# A well-diversified portfolio with 5 asset classes
DIVERSIFIED_PORTFOLIO = [
    {"ticker": "AAPL", "asset_class": "equity_large_cap", "weight": 15.0},
    {"ticker": "MSFT", "asset_class": "equity_large_cap", "weight": 15.0},
    {"ticker": "TSLA", "asset_class": "equity_growth", "weight": 10.0},
    {"ticker": "AMZN", "asset_class": "equity_growth", "weight": 10.0},
    {"ticker": "BND", "asset_class": "bond", "weight": 10.0},
    {"ticker": "AGG", "asset_class": "bond", "weight": 10.0},
    {"ticker": "GLD", "asset_class": "gold", "weight": 5.0},
    {"ticker": "IAU", "asset_class": "gold", "weight": 5.0},
    {"ticker": "SPY", "asset_class": "etf_diversified", "weight": 10.0},
    {"ticker": "VTI", "asset_class": "etf_diversified", "weight": 10.0},
]

# A concentrated portfolio (one stock dominates)
CONCENTRATED_PORTFOLIO = [
    {"ticker": "TSLA", "asset_class": "equity_growth", "weight": 60.0},
    {"ticker": "AAPL", "asset_class": "equity_large_cap", "weight": 20.0},
    {"ticker": "BND", "asset_class": "bond", "weight": 20.0},
]


class TestScorePortfolio:
    """Tests for the main score_portfolio function."""

    def test_returns_required_keys(self):
        """The result should contain all expected keys."""
        result = score_portfolio(
            DIVERSIFIED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        required_keys = [
            "overall_score", "letter_grade", "diversification_score",
            "risk_return_score", "concentration_score", "balance_score",
            "size_score", "explanation", "strengths", "weaknesses",
        ]
        for key in required_keys:
            assert key in result, f"Missing key: {key}"

    def test_overall_score_in_range(self):
        """Overall score should be between 0 and 100."""
        result = score_portfolio(
            DIVERSIFIED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        assert 0 <= result["overall_score"] <= 100

    def test_letter_grade_is_valid(self):
        """Letter grade should be a recognized grade string."""
        result = score_portfolio(
            DIVERSIFIED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        valid_grades = ["A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D"]
        assert result["letter_grade"] in valid_grades

    def test_diversified_scores_higher(self):
        """A diversified portfolio should score higher than a concentrated one."""
        div_result = score_portfolio(
            DIVERSIFIED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        conc_result = score_portfolio(
            CONCENTRATED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        assert div_result["overall_score"] > conc_result["overall_score"]

    def test_explanation_is_not_empty(self):
        """The explanation string should not be empty."""
        result = score_portfolio(
            DIVERSIFIED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        assert len(result["explanation"]) > 20

    def test_strengths_and_weaknesses_are_lists(self):
        """Strengths and weaknesses should be non-empty lists."""
        result = score_portfolio(
            DIVERSIFIED_PORTFOLIO, expected_return=10.0, risk_metric=18.0
        )
        assert isinstance(result["strengths"], list)
        assert isinstance(result["weaknesses"], list)
        assert len(result["strengths"]) > 0
        assert len(result["weaknesses"]) > 0


class TestDiversificationScore:
    """Tests for the _score_diversification function."""

    def test_single_class_scores_low(self):
        """A portfolio with only 1 asset class should score 20."""
        allocs = [{"ticker": "AAPL", "asset_class": "equity", "weight": 100}]
        assert _score_diversification(allocs) == 20.0

    def test_five_classes_scores_100(self):
        """A portfolio with 5 unique asset classes should score 100."""
        assert _score_diversification(DIVERSIFIED_PORTFOLIO) == 100.0

    def test_two_classes_scores_40(self):
        """A portfolio with 2 asset classes should score 40."""
        allocs = [
            {"ticker": "AAPL", "asset_class": "equity", "weight": 50},
            {"ticker": "BND", "asset_class": "bond", "weight": 50},
        ]
        assert _score_diversification(allocs) == 40.0


class TestConcentrationScore:
    """Tests for the _score_concentration function."""

    def test_concentrated_portfolio_scores_low(self):
        """A portfolio with 60% in one stock should score poorly."""
        score = _score_concentration(CONCENTRATED_PORTFOLIO)
        assert score < 50  # Very concentrated = low score

    def test_evenly_spread_scores_high(self):
        """A portfolio with all positions under 15% should score well."""
        allocs = [{"ticker": f"STK{i}", "asset_class": "eq", "weight": 10.0} for i in range(10)]
        score = _score_concentration(allocs)
        assert score >= 85  # Well-spread = high score

    def test_empty_portfolio_scores_zero(self):
        """An empty portfolio should score 0."""
        assert _score_concentration([]) == 0.0


class TestRiskReturnScore:
    """Tests for the _score_risk_return function."""

    def test_good_sharpe_scores_high(self):
        """A portfolio with good risk-adjusted returns should score well."""
        # Return 15%, risk 18% → Sharpe ≈ (15-4)/18 = 0.61
        score = _score_risk_return(15.0, 18.0, "medium")
        assert score > 70

    def test_negative_returns_score_low(self):
        """A portfolio with negative excess returns should score poorly."""
        # Return 2%, risk 25% → Sharpe ≈ (2-4)/25 = -0.08
        score = _score_risk_return(2.0, 25.0, "low")
        assert score < 30

    def test_zero_risk_returns_neutral(self):
        """Zero risk metric should return neutral score."""
        score = _score_risk_return(10.0, 0.0, "medium")
        assert score == 50.0


class TestGradeMapping:
    """Tests for _score_to_grade function."""

    def test_grade_A_plus(self):
        assert _score_to_grade(95) == "A+"

    def test_grade_B(self):
        assert _score_to_grade(72) == "B"

    def test_grade_D(self):
        assert _score_to_grade(40) == "D"

    def test_grade_boundaries(self):
        """Test exact boundary values."""
        assert _score_to_grade(90) == "A+"
        assert _score_to_grade(89) == "A"
        assert _score_to_grade(80) == "A-"
        assert _score_to_grade(75) == "B+"
        assert _score_to_grade(50) == "C-"


class TestSizeScore:
    """Tests for the _score_size function."""

    def test_sweet_spot_scores_100(self):
        """10-12 holdings should score 100 (sweet spot)."""
        allocs = [{"ticker": f"S{i}", "asset_class": "eq", "weight": 10} for i in range(10)]
        assert _score_size(allocs) == 100.0

    def test_too_few_scores_low(self):
        """Only 2 holdings should score 30."""
        allocs = [{"ticker": "A", "asset_class": "eq", "weight": 50},
                  {"ticker": "B", "asset_class": "eq", "weight": 50}]
        assert _score_size(allocs) == 30.0

    def test_empty_scores_zero(self):
        """No holdings → 0 score."""
        assert _score_size([]) == 0.0
