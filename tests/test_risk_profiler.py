# ============================================================
# tests/test_risk_profiler.py — Unit Tests for Risk Profiler
# ============================================================
# Tests the risk scoring engine to ensure correct calculations.
#
# Run with: pytest tests/test_risk_profiler.py -v
# ============================================================

import pytest                                             # Test framework
from backend.schemas.user import RiskQuestionnaireRequest # Schema for test input
from backend.services.risk_profiler import (              # Functions to test
    calculate_risk_score,
    determine_risk_level,
    get_risk_description,
    profile_user_risk,
)


class TestCalculateRiskScore:
    """Tests for the calculate_risk_score function."""

    def test_minimum_risk_score(self):
        """All answers = 1 should give the minimum risk score (1.0)."""
        # Create a questionnaire with all minimum answers
        answers = RiskQuestionnaireRequest(
            investment_horizon=1,
            loss_tolerance=1,
            income_stability=1,
            investment_experience=1,
            primary_goal=1,
            age_range=1,
        )

        score = calculate_risk_score(answers)

        # Score should be 1.0 (minimum on the 1-10 scale)
        assert score == 1.0, f"Expected 1.0, got {score}"

    def test_maximum_risk_score(self):
        """All answers = 4 should give the maximum risk score (10.0)."""
        answers = RiskQuestionnaireRequest(
            investment_horizon=4,
            loss_tolerance=4,
            income_stability=4,
            investment_experience=4,
            primary_goal=4,
            age_range=4,
        )

        score = calculate_risk_score(answers)

        # Score should be 10.0 (maximum on the 1-10 scale)
        assert score == 10.0, f"Expected 10.0, got {score}"

    def test_medium_risk_score(self):
        """All answers = 2-3 should give a medium risk score."""
        answers = RiskQuestionnaireRequest(
            investment_horizon=2,
            loss_tolerance=3,
            income_stability=2,
            investment_experience=3,
            primary_goal=2,
            age_range=3,
        )

        score = calculate_risk_score(answers)

        # Score should be in the medium range (3.5 - 6.5)
        assert 3.0 <= score <= 7.0, f"Expected medium range, got {score}"

    def test_score_is_float(self):
        """Risk score should always be a float."""
        answers = RiskQuestionnaireRequest(
            investment_horizon=3,
            loss_tolerance=2,
            income_stability=3,
            investment_experience=2,
            primary_goal=3,
            age_range=2,
        )

        score = calculate_risk_score(answers)

        assert isinstance(score, float), f"Expected float, got {type(score)}"


class TestDetermineRiskLevel:
    """Tests for the determine_risk_level function."""

    def test_low_risk(self):
        """Scores 0-3.5 should be 'low' risk."""
        assert determine_risk_level(1.0) == "low"
        assert determine_risk_level(2.5) == "low"
        assert determine_risk_level(3.4) == "low"

    def test_medium_risk(self):
        """Scores 3.5-6.5 should be 'medium' risk."""
        assert determine_risk_level(3.5) == "medium"
        assert determine_risk_level(5.0) == "medium"
        assert determine_risk_level(6.4) == "medium"

    def test_high_risk(self):
        """Scores 6.5-10.0 should be 'high' risk."""
        assert determine_risk_level(6.5) == "high"
        assert determine_risk_level(8.0) == "high"
        assert determine_risk_level(10.0) == "high"


class TestGetRiskDescription:
    """Tests for the get_risk_description function."""

    def test_low_description(self):
        """Low risk should return a description about conservative investing."""
        desc = get_risk_description("low")
        assert "conservative" in desc.lower()

    def test_medium_description(self):
        """Medium risk should return a description about balanced investing."""
        desc = get_risk_description("medium")
        assert "balanced" in desc.lower()

    def test_high_description(self):
        """High risk should return a description about aggressive investing."""
        desc = get_risk_description("high")
        assert "aggressive" in desc.lower()

    def test_unknown_level(self):
        """Unknown risk level should return a fallback message."""
        desc = get_risk_description("unknown")
        assert "not recognized" in desc.lower()


class TestProfileUserRisk:
    """Tests for the complete profile_user_risk pipeline."""

    def test_returns_complete_profile(self):
        """profile_user_risk should return score, level, and description."""
        answers = RiskQuestionnaireRequest(
            investment_horizon=3,
            loss_tolerance=3,
            income_stability=3,
            investment_experience=3,
            primary_goal=3,
            age_range=3,
        )

        result = profile_user_risk(answers)

        # Check all required keys are present
        assert "risk_score" in result
        assert "risk_level" in result
        assert "description" in result

        # Check types
        assert isinstance(result["risk_score"], float)
        assert isinstance(result["risk_level"], str)
        assert isinstance(result["description"], str)

        # Check level is valid
        assert result["risk_level"] in ["low", "medium", "high"]
