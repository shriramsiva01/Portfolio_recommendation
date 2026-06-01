# ============================================================
# backend/schemas/portfolio.py — Portfolio Response Schemas
# ============================================================
# Defines the shape of portfolio data returned by the API.
# Includes individual allocation details with both percentage
# weights AND dollar amounts, plus portfolio-level metrics.
# ============================================================

from pydantic import BaseModel, Field          # Base class & field validation
from typing import List, Optional              # Type hints for lists and optional fields
from datetime import datetime                   # For timestamp fields


class AllocationResponse(BaseModel):
    """
    Schema for a single allocation within a portfolio.

    Represents one "slice" of the portfolio pie chart.
    Now includes BOTH percentage weight AND dollar amount.

    Example:
        ticker="AAPL", asset_class="equity", weight=25.0, dollar_amount=2500.0
        means 25% of the portfolio ($2,500) is allocated to Apple stock.
    """

    id: int                                     # Database ID of the allocation
    ticker: str                                 # Stock/asset symbol (e.g., "AAPL")
    asset_class: str                            # Category (e.g., "equity", "bond", "gold")
    weight: float = Field(
        ...,
        description="Allocation percentage (0-100)",  # Documentation for API docs
    )

    # ---- NEW: Dollar Amount ----
    # Shows exactly how much money goes to this asset.
    # This is calculated from: (weight / 100) * total_investment_amount
    dollar_amount: Optional[float] = Field(
        default=None,
        description="Dollar amount allocated (calculated from weight × investment amount)",
    )

    class Config:
        from_attributes = True                  # Read from SQLAlchemy ORM objects


class PortfolioResponse(BaseModel):
    """
    Schema for returning portfolio summary (without allocation details).

    Used when listing all portfolios for a user — shows overview
    without loading all the individual stock allocations.
    Now includes the investment amount.
    """

    id: int                                     # Portfolio database ID
    user_id: int                                # Owner of this portfolio
    portfolio_name: str                         # Descriptive name (e.g., "Balanced Growth")
    expected_return: Optional[float] = None     # Projected annual return percentage
    risk_metric: Optional[float] = None         # Portfolio risk (standard deviation)
    investment_amount: Optional[float] = None   # Total investment amount in USD
    created_at: datetime                        # When this portfolio was generated

    class Config:
        from_attributes = True


class PortfolioDetailResponse(BaseModel):
    """
    Schema for returning a portfolio WITH all its allocations.

    Used when viewing a specific portfolio — includes the full
    breakdown of every stock/asset with percentages AND dollar amounts.

    Example response:
    {
        "id": 1,
        "portfolio_name": "Balanced Growth",
        "investment_amount": 10000.00,
        "allocations": [
            {"ticker": "AAPL", "asset_class": "equity", "weight": 20.0, "dollar_amount": 2000.0},
            {"ticker": "BND", "asset_class": "bond", "weight": 30.0, "dollar_amount": 3000.0},
            ...
        ]
    }
    """

    id: int                                     # Portfolio database ID
    user_id: int                                # Owner
    portfolio_name: str                         # Descriptive name
    expected_return: Optional[float] = None     # Projected return
    risk_metric: Optional[float] = None         # Portfolio risk
    investment_amount: Optional[float] = None   # Total investment in USD
    created_at: datetime                        # Creation timestamp
    allocations: List[AllocationResponse] = []  # List of all allocations in this portfolio

    class Config:
        from_attributes = True


class PortfolioRecommendRequest(BaseModel):
    """
    Schema for requesting a portfolio recommendation.

    Allows the user to specify their investment amount when
    generating a portfolio. If not provided, uses the amount
    stored in the user's profile.
    """

    # ---- Investment Amount (optional override) ----
    # If provided, overrides the user's stored investment amount.
    # If not provided, uses the user's profile investment_amount.
    investment_amount: Optional[float] = Field(
        default=None,
        gt=0,                                   # Must be positive if provided
        examples=[10000.00],
        description="Investment amount in USD (overrides user profile amount if provided)",
    )
