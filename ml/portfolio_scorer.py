# ============================================================
# ml/portfolio_scorer.py — Portfolio Quality Scoring Engine
# ============================================================
# This module evaluates portfolio quality using multiple dimensions:
#
#   1. Diversification Score — How well-spread is the portfolio?
#   2. Risk-Return Score    — Is the return worth the risk?
#   3. Concentration Score  — Any single holding too dominant?
#   4. Balance Score        — Are asset classes well-balanced?
#   5. Overall Score        — Weighted combination of all scores
#
# Each score is 0-100 (higher = better).
# Think of it as a "health checkup" for a portfolio.
#
# DESIGNED FOR FRESHERS: Uses simple math (no advanced quant),
# clearly named functions, and step-by-step calculations.
# ============================================================

import numpy as np                              # Numerical operations (arrays, math)
from typing import Dict, List, Tuple            # Type hints for function signatures


# ============================================================
# SCORE WEIGHTS — How much each dimension contributes to overall
# ============================================================
# These weights sum to 1.0 (100%). Diversification matters most
# because it's the #1 principle of investing ("don't put all eggs
# in one basket").
SCORE_WEIGHTS = {
    "diversification": 0.30,    # 30% — most important: are assets spread out?
    "risk_return": 0.25,        # 25% — is the return proportional to the risk?
    "concentration": 0.20,      # 20% — is any single position too large?
    "balance": 0.15,            # 15% — are asset classes evenly distributed?
    "size": 0.10,               # 10% — does it have enough holdings?
}


def score_portfolio(
    allocations: List[Dict],
    expected_return: float,
    risk_metric: float,
    risk_level: str = "medium",
) -> Dict:
    """
    Generate a comprehensive quality score for a portfolio.

    This is the MAIN function — called by the API to evaluate
    how good a portfolio recommendation is.

    Args:
        allocations: List of allocation dicts, each with keys:
                     'ticker', 'asset_class', 'weight'
                     Example: [{"ticker": "AAPL", "asset_class": "equity_large_cap", "weight": 15.0}]
        expected_return: Portfolio's projected annual return (e.g., 10.5)
        risk_metric: Portfolio's risk/volatility measure (e.g., 18.2)
        risk_level: User's risk level ("low", "medium", "high")

    Returns:
        Dict: Complete scoring breakdown with individual and overall scores,
              plus letter grade and explanation.
              Example:
              {
                  "overall_score": 78.5,
                  "letter_grade": "B+",
                  "diversification_score": 85.0,
                  "risk_return_score": 72.0,
                  "concentration_score": 80.0,
                  "balance_score": 70.0,
                  "size_score": 90.0,
                  "explanation": "...",
                  "strengths": [...],
                  "weaknesses": [...]
              }
    """

    # Step 1: Calculate each individual score (all 0-100)
    div_score = _score_diversification(allocations)
    rr_score = _score_risk_return(expected_return, risk_metric, risk_level)
    conc_score = _score_concentration(allocations)
    bal_score = _score_balance(allocations)
    size_score = _score_size(allocations)

    # Step 2: Calculate weighted overall score
    # Formula: overall = sum(score_i * weight_i) for all dimensions
    # Example: 85*0.30 + 72*0.25 + 80*0.20 + 70*0.15 + 90*0.10 = 78.0
    overall = round(
        div_score * SCORE_WEIGHTS["diversification"]
        + rr_score * SCORE_WEIGHTS["risk_return"]
        + conc_score * SCORE_WEIGHTS["concentration"]
        + bal_score * SCORE_WEIGHTS["balance"]
        + size_score * SCORE_WEIGHTS["size"],
        1,
    )

    # Step 3: Convert numeric score to letter grade
    letter_grade = _score_to_grade(overall)

    # Step 4: Identify strengths and weaknesses
    strengths, weaknesses = _identify_strengths_weaknesses(
        div_score, rr_score, conc_score, bal_score, size_score
    )

    # Step 5: Generate a human-readable explanation
    explanation = _generate_score_explanation(
        overall, letter_grade, div_score, rr_score, conc_score, risk_level
    )

    return {
        "overall_score": overall,
        "letter_grade": letter_grade,
        "diversification_score": round(div_score, 1),
        "risk_return_score": round(rr_score, 1),
        "concentration_score": round(conc_score, 1),
        "balance_score": round(bal_score, 1),
        "size_score": round(size_score, 1),
        "explanation": explanation,
        "strengths": strengths,
        "weaknesses": weaknesses,
    }


# ============================================================
# INDIVIDUAL SCORE FUNCTIONS (each returns 0-100)
# ============================================================


def _score_diversification(allocations: List[Dict]) -> float:
    """
    Score how diversified the portfolio is across asset classes.

    A portfolio with assets in 5 different classes (equity, bonds,
    gold, ETFs, growth) is more diversified than one with only
    equities. More classes = higher score.

    Scoring:
      1 class  → 20/100 (terrible — zero diversification)
      2 classes → 40/100 (poor)
      3 classes → 60/100 (okay)
      4 classes → 80/100 (good)
      5+ classes → 100/100 (excellent)

    Args:
        allocations: List of allocation dicts with 'asset_class' key

    Returns:
        float: Diversification score (0-100)
    """

    # Count unique asset classes in the portfolio
    # set() removes duplicates, len() counts what's left
    unique_classes = set(a["asset_class"] for a in allocations)
    num_classes = len(unique_classes)

    # Map number of classes to a score (simple linear scaling)
    # min() caps the score at 100 (can't score more than 100)
    score = min(100.0, num_classes * 20.0)

    return score


def _score_risk_return(
    expected_return: float,
    risk_metric: float,
    risk_level: str,
) -> float:
    """
    Score how well the risk-return tradeoff matches the user's risk level.

    A good portfolio has returns proportional to its risk.
    We use a simplified Sharpe-like ratio and compare it to
    what's appropriate for the user's risk level.

    For LOW risk users: return/risk ratio > 0.6 is great
    For MEDIUM risk users: return/risk ratio > 0.5 is great
    For HIGH risk users: return/risk ratio > 0.4 is great
    (High-risk portfolios naturally have lower ratios because
    they accept more risk for potentially higher absolute returns)

    Args:
        expected_return: Annual return percentage (e.g., 10.5)
        risk_metric: Risk/volatility percentage (e.g., 18.2)
        risk_level: "low", "medium", or "high"

    Returns:
        float: Risk-return score (0-100)
    """

    # Guard against division by zero
    if risk_metric <= 0:
        return 50.0  # Neutral score if no risk data

    # Calculate return-to-risk ratio (simplified Sharpe)
    # Sharpe Ratio = (Return - Risk-Free Rate) / Risk
    # Using 4% as approximate risk-free rate (T-bill)
    risk_free_rate = 4.0
    sharpe = (expected_return - risk_free_rate) / risk_metric

    # Define what a "target" Sharpe ratio is for each risk level
    # Low-risk investors need a higher ratio (must justify even small risk)
    # High-risk investors accept lower ratios (more risk is expected)
    target_sharpe = {"low": 0.6, "medium": 0.5, "high": 0.4}
    target = target_sharpe.get(risk_level, 0.5)

    # Score: how close is the actual Sharpe to the target?
    # If Sharpe >= target → score approaches 100
    # If Sharpe is much lower → score drops toward 0
    # Formula: (sharpe / target) * 80, capped at 100
    if sharpe >= target:
        score = min(100.0, 80.0 + (sharpe - target) * 40.0)
    elif sharpe > 0:
        score = (sharpe / target) * 80.0
    else:
        # Negative Sharpe means returns don't even beat risk-free rate
        score = max(0.0, 20.0 + sharpe * 20.0)

    return score


def _score_concentration(allocations: List[Dict]) -> float:
    """
    Score portfolio concentration (penalize oversized positions).

    A well-balanced portfolio shouldn't have any single holding
    dominating. This score penalizes portfolios where one asset
    takes up too large a percentage.

    Scoring:
      Max position < 10% → 100 (excellent spread)
      Max position 10-15% → 85
      Max position 15-20% → 70
      Max position 20-30% → 50
      Max position > 30%  → 30 (too concentrated)

    Args:
        allocations: List of allocation dicts with 'weight' key

    Returns:
        float: Concentration score (0-100)
    """

    if not allocations:
        return 0.0

    # Find the largest single position
    max_weight = max(a["weight"] for a in allocations)

    # Score based on how concentrated the largest position is
    if max_weight <= 10:
        score = 100.0
    elif max_weight <= 15:
        # Linear interpolation between 100 and 85
        score = 100.0 - (max_weight - 10) * 3.0
    elif max_weight <= 20:
        score = 85.0 - (max_weight - 15) * 3.0
    elif max_weight <= 30:
        score = 70.0 - (max_weight - 20) * 2.0
    else:
        score = max(10.0, 50.0 - (max_weight - 30) * 1.0)

    return score


def _score_balance(allocations: List[Dict]) -> float:
    """
    Score how evenly distributed the portfolio is across asset classes.

    A perfectly balanced portfolio has equal weight in each class.
    We measure the standard deviation of class weights — lower
    deviation means more balanced = higher score.

    Example:
      [30%, 30%, 20%, 20%] → small std dev → high score
      [70%, 10%, 10%, 10%] → large std dev → low score

    Args:
        allocations: List of allocation dicts with 'asset_class' and 'weight' keys

    Returns:
        float: Balance score (0-100)
    """

    if not allocations:
        return 0.0

    # Aggregate weights by asset class
    # If AAPL (15%) and MSFT (15%) are both equity_large_cap → total = 30%
    class_weights = {}
    for alloc in allocations:
        cls = alloc["asset_class"]
        class_weights[cls] = class_weights.get(cls, 0) + alloc["weight"]

    # Get the list of class weights
    weights = list(class_weights.values())

    if len(weights) <= 1:
        return 20.0  # Only 1 class = terrible balance

    # Calculate standard deviation of class weights
    # np.std() measures how spread out the numbers are from the average
    # Lower std dev = more balanced = higher score
    std_dev = float(np.std(weights))

    # Calculate what a "perfect" balance would be
    # If we have 5 classes, perfect = 20% each, std_dev = 0
    perfect_weight = 100.0 / len(weights)

    # Score: inversely proportional to std deviation
    # Max possible std dev for 2 items summing to 100 is 50
    # We normalize against this maximum
    max_std = 50.0
    score = max(0.0, 100.0 - (std_dev / max_std) * 100.0)

    return score


def _score_size(allocations: List[Dict]) -> float:
    """
    Score the portfolio based on number of holdings.

    Too few holdings = underdiversified.
    Too many holdings = overdiversified (diminishing returns).
    Sweet spot: 8-12 holdings for a personal portfolio.

    Scoring:
      1-3 holdings → 30 (too few)
      4-6 holdings → 60
      7-9 holdings → 85
      10-12 holdings → 100 (sweet spot)
      13+ holdings → 90 (slight penalty for complexity)

    Args:
        allocations: List of allocation dicts

    Returns:
        float: Size score (0-100)
    """

    n = len(allocations)

    if n <= 0:
        return 0.0
    elif n <= 3:
        return 30.0
    elif n <= 6:
        return 60.0
    elif n <= 9:
        return 85.0
    elif n <= 12:
        return 100.0
    else:
        return 90.0


# ============================================================
# HELPER FUNCTIONS
# ============================================================


def _score_to_grade(score: float) -> str:
    """
    Convert a numeric score (0-100) to a letter grade.

    Grading scale (similar to academic grades):
      90-100 → A+
      85-89  → A
      80-84  → A-
      75-79  → B+
      70-74  → B
      65-69  → B-
      60-64  → C+
      55-59  → C
      50-54  → C-
      Below 50 → D

    Args:
        score: Numeric score (0-100)

    Returns:
        str: Letter grade string
    """

    # Python doesn't have switch/case (until 3.10), so we use if/elif
    if score >= 90:
        return "A+"
    elif score >= 85:
        return "A"
    elif score >= 80:
        return "A-"
    elif score >= 75:
        return "B+"
    elif score >= 70:
        return "B"
    elif score >= 65:
        return "B-"
    elif score >= 60:
        return "C+"
    elif score >= 55:
        return "C"
    elif score >= 50:
        return "C-"
    else:
        return "D"


def _identify_strengths_weaknesses(
    div_score: float,
    rr_score: float,
    conc_score: float,
    bal_score: float,
    size_score: float,
) -> Tuple[List[str], List[str]]:
    """
    Identify portfolio strengths and weaknesses based on scores.

    Scores ≥ 75 are "strengths" (things going well).
    Scores < 60 are "weaknesses" (things to improve).
    Scores 60-74 are neutral (not flagged either way).

    Args:
        Individual scores from each dimension

    Returns:
        Tuple[List[str], List[str]]: (strengths list, weaknesses list)
    """

    strengths = []    # Things going well
    weaknesses = []   # Things to improve

    # Check each score dimension
    if div_score >= 75:
        strengths.append("Well-diversified across multiple asset classes")
    elif div_score < 60:
        weaknesses.append("Limited diversification — consider adding more asset classes")

    if rr_score >= 75:
        strengths.append("Strong risk-adjusted returns (good Sharpe ratio)")
    elif rr_score < 60:
        weaknesses.append("Risk-return tradeoff could be improved — returns may not justify the risk")

    if conc_score >= 75:
        strengths.append("No single position dominates the portfolio")
    elif conc_score < 60:
        weaknesses.append("High concentration risk — largest position may be too big")

    if bal_score >= 75:
        strengths.append("Asset classes are evenly balanced")
    elif bal_score < 60:
        weaknesses.append("Uneven distribution across asset classes — consider rebalancing")

    if size_score >= 75:
        strengths.append("Good number of holdings for diversification")
    elif size_score < 60:
        weaknesses.append("Too few holdings — consider adding more assets")

    # Ensure we always return something
    if not strengths:
        strengths.append("Portfolio meets basic diversification requirements")
    if not weaknesses:
        weaknesses.append("No major weaknesses identified")

    return strengths, weaknesses


def _generate_score_explanation(
    overall: float,
    grade: str,
    div_score: float,
    rr_score: float,
    conc_score: float,
    risk_level: str,
) -> str:
    """
    Generate a human-readable explanation of the portfolio score.

    Writes a 2-3 sentence summary that a beginner investor can understand.

    Args:
        overall: Overall score (0-100)
        grade: Letter grade (A+, B, etc.)
        div_score: Diversification score
        rr_score: Risk-return score
        conc_score: Concentration score
        risk_level: User's risk level

    Returns:
        str: Multi-sentence explanation
    """

    explanation = f"Your portfolio scores {overall}/100 (Grade: {grade}). "

    # Comment on the strongest dimension
    if div_score >= 80:
        explanation += "Excellent diversification across asset classes. "
    elif div_score >= 60:
        explanation += "Moderate diversification — room for improvement. "
    else:
        explanation += "Limited diversification is the main area to address. "

    # Comment on risk-return fit
    if rr_score >= 75:
        explanation += f"The risk-return profile is well-suited for a {risk_level}-risk investor."
    elif rr_score >= 50:
        explanation += f"The risk-return balance is acceptable for a {risk_level}-risk investor."
    else:
        explanation += f"Consider adjusting allocations to better match your {risk_level}-risk profile."

    return explanation
