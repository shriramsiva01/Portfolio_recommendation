# ============================================================
# backend/services/risk_profiler.py — Risk Scoring Engine
# ============================================================
# This module contains the logic for computing a user's risk
# profile based on their questionnaire answers.
#
# HOW IT WORKS:
#   1. User answers 6 questions (each answer is 1-4)
#   2. Each answer is multiplied by a WEIGHT (some questions
#      matter more than others — e.g., loss tolerance is more
#      important than age for risk assessment)
#   3. Weighted scores are summed and normalized to a 1-10 scale
#   4. The numeric score maps to a risk LEVEL: low/medium/high
#   5. A human-readable description is generated
# ============================================================

from backend.schemas.user import RiskQuestionnaireRequest  # Type hint for the questionnaire data


# ---- Question Weights ----
# These weights reflect how much each factor contributes to risk tolerance.
# Higher weight = more influence on the final risk score.
# The weights sum to 1.0 (100%) for easy normalization.
QUESTION_WEIGHTS = {
    "investment_horizon": 0.20,    # 20% — longer horizon = can take more risk
    "loss_tolerance": 0.25,        # 25% — most important: how do you react to losses?
    "income_stability": 0.15,      # 15% — stable income = can afford more risk
    "investment_experience": 0.15, # 15% — experienced investors understand risk better
    "primary_goal": 0.15,          # 15% — growth goals = higher risk tolerance
    "age_range": 0.10,             # 10% — younger = more time to recover from losses
}

# ---- Risk Level Thresholds ----
# After computing the weighted score (1-10 scale):
#   1.0 - 3.5  → Low Risk     (conservative investor)
#   3.5 - 6.5  → Medium Risk  (balanced investor)
#   6.5 - 10.0 → High Risk    (aggressive investor)
RISK_THRESHOLDS = {
    "low": (0.0, 3.5),      # Score range for low risk
    "medium": (3.5, 6.5),   # Score range for medium risk
    "high": (6.5, 10.0),    # Score range for high risk
}

# ---- Risk Descriptions ----
# Human-readable explanations for each risk level.
# These are displayed to the user after completing the questionnaire.
RISK_DESCRIPTIONS = {
    "low": (
        "You are a conservative investor. You prefer stability over high returns "
        "and are uncomfortable with significant portfolio fluctuations. Your ideal "
        "portfolio focuses on bonds, blue-chip stocks, and stable value funds."
    ),
    "medium": (
        "You are a balanced investor. You seek a mix of growth and stability, "
        "willing to accept moderate fluctuations for better returns. Your ideal "
        "portfolio blends equities with bonds and some alternative assets."
    ),
    "high": (
        "You are an aggressive investor. You prioritize maximum growth and are "
        "comfortable with significant short-term losses for potentially higher "
        "long-term returns. Your ideal portfolio is equity-heavy with growth stocks."
    ),
}


def calculate_risk_score(answers: RiskQuestionnaireRequest) -> float:
    """
    Calculate a numeric risk score from questionnaire answers.

    Algorithm:
      1. For each question, multiply the answer (1-4) by its weight
      2. Sum all weighted values → raw score (range: 1.0 to 4.0)
      3. Normalize to 1-10 scale: score = ((raw - 1) / 3) * 9 + 1
         This maps:  raw=1 → score=1,  raw=4 → score=10

    Args:
        answers: RiskQuestionnaireRequest with 6 integer answers (1-4 each)

    Returns:
        float: Risk score on a 1.0 to 10.0 scale, rounded to 1 decimal place
    """

    # Step 1: Calculate weighted sum of all answers
    # answers.dict() converts the Pydantic model to a dictionary:
    #   {"investment_horizon": 3, "loss_tolerance": 2, ...}
    raw_score = 0.0  # Start with zero

    # Convert the Pydantic model to a dictionary to iterate over answers
    answers_dict = answers.model_dump()  # Pydantic v2 method (was .dict() in v1)

    for question_name, answer_value in answers_dict.items():
        # Skip fields that aren't risk questions (e.g., investment_amount)
        # Only process fields that have a defined weight
        if question_name not in QUESTION_WEIGHTS:
            continue

        # Look up the weight for this question
        weight = QUESTION_WEIGHTS[question_name]

        # Multiply answer by weight and add to running total
        # Example: loss_tolerance=3, weight=0.25 → contribution = 0.75
        raw_score += answer_value * weight

    # Step 2: Normalize to 1-10 scale
    # raw_score ranges from 1.0 (all 1s) to 4.0 (all 4s)
    # Formula: ((raw - min) / (max - min)) * (new_max - new_min) + new_min
    # Simplified: ((raw - 1) / 3) * 9 + 1
    normalized_score = ((raw_score - 1.0) / 3.0) * 9.0 + 1.0

    # Round to 1 decimal place for clean display
    return round(normalized_score, 1)


def determine_risk_level(score: float) -> str:
    """
    Convert a numeric risk score to a categorical risk level.

    Uses the RISK_THRESHOLDS dictionary to map score ranges to levels:
      1.0 - 3.5  → "low"
      3.5 - 6.5  → "medium"
      6.5 - 10.0 → "high"

    Args:
        score: Numeric risk score (1.0 to 10.0)

    Returns:
        str: Risk level — "low", "medium", or "high"
    """

    # Iterate over threshold ranges to find which one the score falls into
    for level, (lower_bound, upper_bound) in RISK_THRESHOLDS.items():
        if lower_bound <= score < upper_bound:
            return level  # Return the matching risk level

    # If score is exactly 10.0, it falls outside all ranges (high's upper bound is 10.0)
    # So we default to "high" for the maximum score
    return "high"


def get_risk_description(risk_level: str) -> str:
    """
    Get a human-readable description for a risk level.

    Args:
        risk_level: One of "low", "medium", "high"

    Returns:
        str: Detailed description of what this risk level means
    """

    # .get() returns the value for the key, or a default message if key not found
    return RISK_DESCRIPTIONS.get(
        risk_level,
        "Risk level not recognized. Please retake the questionnaire."
    )


def profile_user_risk(answers: RiskQuestionnaireRequest) -> dict:
    """
    Complete risk profiling pipeline — the main function called by the API.

    Takes raw questionnaire answers and returns a complete risk profile
    with score, level, and description.

    Args:
        answers: RiskQuestionnaireRequest with all 6 answers

    Returns:
        dict: {
            "risk_score": 7.2,
            "risk_level": "high",
            "description": "You are an aggressive investor..."
        }
    """

    # Step 1: Calculate the numeric score from answers
    score = calculate_risk_score(answers)

    # Step 2: Determine the categorical risk level from the score
    level = determine_risk_level(score)

    # Step 3: Get the human-readable description for this level
    description = get_risk_description(level)

    # Return a dictionary with all three components
    return {
        "risk_score": score,          # e.g., 7.2
        "risk_level": level,          # e.g., "high"
        "description": description,   # e.g., "You are an aggressive investor..."
    }
