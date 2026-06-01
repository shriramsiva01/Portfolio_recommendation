# ============================================================
# backend/schemas/user.py — User Request/Response Schemas
# ============================================================
# Pydantic schemas define the SHAPE of data going in and out of the API.
# They are separate from ORM models because:
#   - ORM models define what's in the DATABASE
#   - Schemas define what's in the API REQUEST/RESPONSE
#
# This separation is important because:
#   1. You may not want to expose all DB columns in the API
#   2. Request data may differ from what's stored (e.g., no id on create)
#   3. Validation rules may differ from DB constraints
# ============================================================

from pydantic import BaseModel, EmailStr, Field  # Base class & validators for schemas
from typing import Optional                       # For fields that can be None
from datetime import datetime                      # For timestamp fields


class UserCreate(BaseModel):
    """
    Schema for creating a new user (POST /api/users/register).

    Accepts name, email, and optionally an investment amount
    and risk tolerance. Risk profile can also be set later
    via the questionnaire endpoint.
    """

    # Field() adds extra validation & documentation to the field
    name: str = Field(
        ...,                                  # ... means "required" (no default value)
        min_length=1,                         # Must be at least 1 character
        max_length=100,                       # Can't exceed 100 characters
        examples=["Alice Johnson"],           # Example shown in Swagger docs
        description="User's full name",       # Description shown in API docs
    )

    email: str = Field(
        ...,                                  # Required
        min_length=5,                         # Minimum email length
        max_length=255,                       # Maximum email length
        examples=["alice@example.com"],       # Example for docs
        description="User's email address (must be unique)",
    )

    # ---- NEW: Investment Amount (optional at registration) ----
    # Users can specify how much they want to invest upfront.
    # This is used to calculate dollar amounts in portfolio allocations.
    investment_amount: Optional[float] = Field(
        default=None,                         # Optional — can be set later
        gt=0,                                 # Must be positive (if provided)
        examples=[10000.00],                  # Example: $10,000
        description="Total investment amount in USD (optional, can be set later)",
    )

    # ---- NEW: Direct Risk Tolerance (optional shortcut) ----
    # Instead of taking the 6-question questionnaire, users can
    # directly specify their risk tolerance as low/medium/high.
    # This is a simpler alternative for quick portfolio generation.
    risk_tolerance: Optional[str] = Field(
        default=None,                         # Optional — can use questionnaire instead
        examples=["medium"],
        description="Risk tolerance: 'low', 'medium', or 'high' (optional shortcut)",
    )


class UserResponse(BaseModel):
    """
    Schema for returning user data in API responses.

    Includes all user fields including the auto-generated id,
    optional risk profile fields, and investment amount.
    """

    id: int                                    # Auto-generated database ID
    name: str                                  # User's name
    email: str                                 # User's email
    risk_level: Optional[str] = None           # "low", "medium", or "high" (None if not yet assessed)
    risk_score: Optional[float] = None         # Numeric risk score (None if not yet assessed)
    investment_amount: Optional[float] = None  # Investment amount in USD (None if not set)
    created_at: datetime                       # When the user was created

    class Config:
        """
        Pydantic configuration for this schema.

        from_attributes = True (formerly orm_mode = True in Pydantic v1):
        Tells Pydantic to read data from ORM model attributes (user.name)
        instead of dictionary keys (user["name"]). This is needed because
        SQLAlchemy returns ORM objects, not dictionaries.
        """
        from_attributes = True


class RiskToleranceRequest(BaseModel):
    """
    Schema for setting risk tolerance directly (simple mode).

    Instead of answering 6 questions, users can directly specify
    their risk level. This is a beginner-friendly shortcut.

    Optionally includes the investment amount.
    """

    # Risk tolerance — must be one of the three valid levels
    risk_tolerance: str = Field(
        ...,                                   # Required
        examples=["medium"],
        description="Risk tolerance level: 'low', 'medium', or 'high'",
    )

    # Investment amount — how much money to invest
    investment_amount: Optional[float] = Field(
        default=None,                          # Optional
        gt=0,                                  # Must be positive if provided
        examples=[10000.00],
        description="Total investment amount in USD",
    )


class RiskQuestionnaireRequest(BaseModel):
    """
    Schema for submitting risk questionnaire answers (detailed mode).

    The frontend sends the user's answers to 6 risk assessment questions.
    Each answer is an integer (1-4) representing the chosen option.
    Higher numbers generally indicate higher risk tolerance.

    Questions:
      1. Investment horizon (1=<1yr, 2=1-3yr, 3=3-5yr, 4=5+yr)
      2. Loss tolerance (1=sell immediately, 4=buy more)
      3. Income stability (1=unstable, 4=very stable)
      4. Investment experience (1=none, 4=expert)
      5. Primary goal (1=preserve capital, 4=maximum growth)
      6. Age range (1=55+, 2=40-54, 3=25-39, 4=18-24)
    """

    # Each question answer is an integer between 1 and 4
    investment_horizon: int = Field(
        ...,                                   # Required
        ge=1,                                  # Greater than or equal to 1
        le=4,                                  # Less than or equal to 4
        description="1=<1yr, 2=1-3yr, 3=3-5yr, 4=5+yr",
    )

    loss_tolerance: int = Field(
        ..., ge=1, le=4,
        description="1=sell all, 2=sell some, 3=hold, 4=buy more",
    )

    income_stability: int = Field(
        ..., ge=1, le=4,
        description="1=unstable, 2=somewhat stable, 3=stable, 4=very stable",
    )

    investment_experience: int = Field(
        ..., ge=1, le=4,
        description="1=none, 2=beginner, 3=intermediate, 4=expert",
    )

    primary_goal: int = Field(
        ..., ge=1, le=4,
        description="1=preserve capital, 2=income, 3=growth, 4=aggressive growth",
    )

    age_range: int = Field(
        ..., ge=1, le=4,
        description="1=55+, 2=40-54, 3=25-39, 4=18-24",
    )

    # ---- NEW: Investment amount can also be provided with the questionnaire ----
    investment_amount: Optional[float] = Field(
        default=None,
        gt=0,
        examples=[10000.00],
        description="Total investment amount in USD (optional)",
    )


class RiskProfileResponse(BaseModel):
    """
    Schema for returning the computed risk profile.

    After processing the questionnaire or direct input, we return:
      - risk_level: categorical label (low/medium/high)
      - risk_score: numeric score on a 1-10 scale
      - description: human-readable explanation
      - investment_amount: the investment amount (if provided)
    """

    user_id: int                               # Which user this profile belongs to
    risk_level: str                            # "low", "medium", or "high"
    risk_score: float                          # Numeric score (1.0 to 10.0)
    description: str                           # Human-readable risk description
    investment_amount: Optional[float] = None  # Investment amount if provided

    class Config:
        from_attributes = True                 # Allow reading from ORM objects
