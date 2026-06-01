# ============================================================
# backend/routers/portfolio.py — Portfolio API Endpoints
# ============================================================
# Handles portfolio recommendation, retrieval, detail views,
# and portfolio history. All routes are prefixed with /api/portfolio.
#
# ENDPOINTS:
#   POST /api/portfolio/recommend/{user_id}     — Generate a portfolio
#   GET  /api/portfolio/{user_id}               — List all portfolios (history)
#   GET  /api/portfolio/detail/{portfolio_id}   — Get specific portfolio details
#   GET  /api/portfolio/history/{user_id}       — Full portfolio history with allocations
# ============================================================

from fastapi import APIRouter, Depends, HTTPException, status  # FastAPI routing tools
from sqlalchemy.orm import Session                              # Database session
from backend.database import get_db                             # DB dependency injection
from backend.models.user import User                            # User ORM model
from backend.models.portfolio import Portfolio                  # Portfolio ORM model
from backend.schemas.portfolio import (                        # Pydantic schemas
    PortfolioResponse,
    PortfolioDetailResponse,
    PortfolioRecommendRequest,
)
from backend.services.portfolio_engine import generate_portfolio  # Portfolio generation service
from typing import List, Optional                                 # Type hints


# ---- Create the Router ----
router = APIRouter(
    prefix="/api/portfolio",   # URL prefix for all portfolio routes
    tags=["Portfolio"],        # Swagger UI grouping
)


# ============================================================
# POST /api/portfolio/recommend/{user_id} — Generate a portfolio
# ============================================================
@router.post(
    "/recommend/{user_id}",
    response_model=PortfolioDetailResponse,       # Return full portfolio with allocations
    status_code=status.HTTP_201_CREATED,
    summary="Generate portfolio recommendation",
)
def recommend_portfolio(
    user_id: int,                                 # From URL path
    request: Optional[PortfolioRecommendRequest] = None,  # Optional body with investment_amount
    db: Session = Depends(get_db),                # Injected DB session
):
    """
    Generate a personalized portfolio recommendation based on the user's risk profile.

    The user must have a completed risk profile (via questionnaire or direct tolerance).
    The portfolio engine selects appropriate assets and weights based on
    the user's risk level (low/medium/high).

    If an investment_amount is provided in the request body, dollar amounts
    are calculated for each allocation. Otherwise, only percentages are returned.

    **Workflow:**
    1. Validate user exists and has a risk profile
    2. Determine investment amount (from request body → user profile → None)
    3. Generate portfolio using the portfolio engine
    4. Save to database with portfolio history
    5. Return the complete portfolio with allocations + dollar amounts

    **Request Body (optional):**
    ```json
    {
        "investment_amount": 10000.00
    }
    ```
    """

    # Step 1: Find the user
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Step 2: Check if user has a risk profile
    if not user.risk_level:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User has not set their risk tolerance. "
                   "Please use POST /api/users/{user_id}/risk-tolerance "
                   "or POST /api/users/{user_id}/risk-profile first.",
        )

    # Step 3: Determine the investment amount
    # Priority: request body > user profile > None
    # This allows overriding the stored amount for a specific portfolio
    investment_amount = None

    if request and request.investment_amount is not None:
        # Use the amount from the request body (overrides stored amount)
        investment_amount = request.investment_amount

        # Also update the user's stored amount for future use
        user.investment_amount = investment_amount
        db.commit()
        db.refresh(user)

    elif user.investment_amount is not None:
        # Fall back to the user's stored investment amount
        investment_amount = user.investment_amount

    # Step 4: Generate the portfolio using the service layer
    # This creates Portfolio + Allocation records in the database
    portfolio = generate_portfolio(
        user_id=user.id,
        risk_level=user.risk_level,
        db=db,
        investment_amount=investment_amount,    # Pass the investment amount
    )

    # Step 5: Return the portfolio (FastAPI serializes using PortfolioDetailResponse)
    return portfolio


# ============================================================
# GET /api/portfolio/{user_id} — Get all portfolios for a user
# ============================================================
@router.get(
    "/{user_id}",
    response_model=List[PortfolioResponse],       # Return a list of portfolio summaries
    summary="Get all portfolios for a user",
)
def get_user_portfolios(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieve all portfolio recommendations generated for a specific user.

    Returns a list of portfolio summaries (without individual allocations).
    Each entry represents a portfolio that was generated at a specific time,
    serving as the user's portfolio history.

    To see allocations, use: GET /api/portfolio/detail/{portfolio_id}
    """

    # Step 1: Verify user exists
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Step 2: Query all portfolios for this user
    # .order_by() sorts by creation date, newest first
    portfolios = (
        db.query(Portfolio)
        .filter(Portfolio.user_id == user_id)     # WHERE user_id = ?
        .order_by(Portfolio.created_at.desc())     # ORDER BY created_at DESC
        .all()                                     # Execute → list of portfolios
    )

    return portfolios


# ============================================================
# GET /api/portfolio/detail/{portfolio_id} — Get portfolio details
# ============================================================
@router.get(
    "/detail/{portfolio_id}",
    response_model=PortfolioDetailResponse,       # Return portfolio WITH allocations
    summary="Get portfolio with allocations",
)
def get_portfolio_detail(
    portfolio_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieve a specific portfolio with all its individual stock allocations.

    Returns the complete portfolio breakdown including each ticker,
    asset class, allocation weight percentage, and dollar amount.
    """

    # Query the portfolio by ID
    # The 'selectin' lazy loading we set in the model means allocations
    # are loaded automatically in the same query
    portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio with ID {portfolio_id} not found.",
        )

    return portfolio


# ============================================================
# GET /api/portfolio/history/{user_id} — Full portfolio history
# ============================================================
@router.get(
    "/history/{user_id}",
    response_model=List[PortfolioDetailResponse],  # Full portfolios WITH allocations
    summary="Get full portfolio history with allocations",
)
def get_portfolio_history(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieve the complete portfolio history for a user.

    Unlike GET /api/portfolio/{user_id} which returns summaries only,
    this endpoint returns FULL portfolio details with all allocations
    and dollar amounts for every portfolio ever generated for the user.

    This is useful for:
      - Tracking how recommendations changed over time
      - Comparing portfolios generated with different risk levels
      - Reviewing past investment strategies
    """

    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Query all portfolios with allocations loaded (via selectin lazy loading)
    portfolios = (
        db.query(Portfolio)
        .filter(Portfolio.user_id == user_id)
        .order_by(Portfolio.created_at.desc())     # Newest first
        .all()
    )

    if not portfolios:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No portfolio history found for user {user_id}. "
                   f"Generate a portfolio first via POST /api/portfolio/recommend/{user_id}",
        )

    return portfolios
