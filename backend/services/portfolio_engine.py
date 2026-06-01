# ============================================================
# backend/services/portfolio_engine.py — Portfolio Recommendation Engine
# ============================================================
# This module generates personalized portfolio recommendations
# based on a user's risk level. It selects appropriate assets
# and assigns allocation weights using predefined templates.
#
# HOW IT WORKS:
#   1. Look up the user's risk level (low/medium/high)
#   2. Select an allocation template for that risk level
#   3. Each template defines asset class weights (e.g., 40% equity, 30% bonds)
#   4. Within each asset class, pick specific tickers
#   5. Calculate expected return and risk metrics
#   6. If investment_amount is provided, calculate dollar amounts
#   7. Save the portfolio and allocations to the database
#
# ENHANCED: Now accepts investment_amount and calculates dollar
# allocations for each asset (e.g., $2,500 in AAPL out of $10,000).
# ============================================================

from sqlalchemy.orm import Session                                # Database session type hint
from backend.models.portfolio import Portfolio, Allocation        # ORM models
from backend.models.user import User                              # User model
from typing import Dict, List, Optional, Tuple                    # Type hints


# ============================================================
# ASSET UNIVERSE — All available assets organized by class
# ============================================================
# Each entry: (ticker, full_name, expected_annual_return, annual_volatility)
# These values are approximate historical averages used for demonstration.

ASSET_UNIVERSE: Dict[str, List[Tuple[str, str, float, float]]] = {
    "equity_large_cap": [
        # Large, stable companies — lower risk within equities
        ("AAPL", "Apple Inc.", 0.15, 0.25),           # ~15% return, ~25% volatility
        ("MSFT", "Microsoft Corp.", 0.14, 0.23),      # Strong and consistent
        ("GOOGL", "Alphabet Inc.", 0.13, 0.24),       # Tech giant
        ("JNJ", "Johnson & Johnson", 0.08, 0.15),     # Healthcare — defensive stock
        ("PG", "Procter & Gamble", 0.07, 0.14),       # Consumer staples — very stable
    ],
    "equity_growth": [
        # High-growth companies — higher returns but more volatile
        ("TSLA", "Tesla Inc.", 0.25, 0.50),            # Electric vehicles — very volatile
        ("AMZN", "Amazon.com", 0.16, 0.28),            # E-commerce & cloud
        ("NVDA", "NVIDIA Corp.", 0.30, 0.45),           # AI/GPU leader
        ("META", "Meta Platforms", 0.18, 0.35),         # Social media & metaverse
    ],
    "bond": [
        # Bonds — much lower returns but very stable (safe haven)
        ("BND", "Vanguard Total Bond ETF", 0.03, 0.04),  # Broad bond market
        ("AGG", "iShares Core US Aggregate Bond", 0.03, 0.04),  # Similar bond ETF
        ("TLT", "iShares 20+ Year Treasury Bond", 0.04, 0.12),  # Long-term bonds
    ],
    "gold": [
        # Gold — hedge against inflation and market crashes
        ("GLD", "SPDR Gold Shares", 0.06, 0.15),       # Physical gold ETF
        ("IAU", "iShares Gold Trust", 0.06, 0.15),     # Another gold ETF
    ],
    "etf_diversified": [
        # Broad market ETFs — instant diversification
        ("SPY", "S&P 500 ETF", 0.10, 0.18),            # Tracks the S&P 500 index
        ("VTI", "Vanguard Total Stock Market", 0.10, 0.18),  # All US stocks
        ("QQQ", "Invesco QQQ Trust", 0.14, 0.22),      # Tech-heavy NASDAQ 100
    ],
}


# ============================================================
# ALLOCATION TEMPLATES — Asset class weights by risk level
# ============================================================
# Each template defines what PERCENTAGE of the portfolio goes to
# each asset class. The weights sum to 100.

ALLOCATION_TEMPLATES = {
    "low": {
        # Conservative: heavy bonds, some blue-chips, gold for safety
        "name": "Conservative Shield",
        "allocations": {
            "bond": 40,                  # 40% in bonds (stability)
            "equity_large_cap": 25,      # 25% in safe large-cap stocks
            "gold": 15,                  # 15% in gold (inflation hedge)
            "etf_diversified": 15,       # 15% in broad market ETFs
            "equity_growth": 5,          # 5% in growth (small upside exposure)
        },
    },
    "medium": {
        # Balanced: mix of growth and stability
        "name": "Balanced Growth",
        "allocations": {
            "equity_large_cap": 30,      # 30% in blue-chip stocks
            "equity_growth": 20,         # 20% in growth stocks
            "bond": 20,                  # 20% in bonds
            "etf_diversified": 20,       # 20% in broad ETFs
            "gold": 10,                  # 10% in gold
        },
    },
    "high": {
        # Aggressive: heavy equities, minimal bonds
        "name": "Aggressive Alpha",
        "allocations": {
            "equity_growth": 35,         # 35% in growth stocks (highest risk/reward)
            "equity_large_cap": 30,      # 30% in large-cap stocks
            "etf_diversified": 20,       # 20% in broad ETFs (NASDAQ-heavy)
            "gold": 10,                  # 10% in gold
            "bond": 5,                   # 5% in bonds (minimal safety net)
        },
    },
}


def select_assets_for_class(
    asset_class: str,
    target_weight: float,
    max_assets: int = 2,
) -> List[dict]:
    """
    Select specific assets from an asset class and distribute the weight among them.

    For example, if asset_class="equity_large_cap" and target_weight=30,
    and max_assets=2, we might return:
      [{"ticker": "AAPL", "weight": 15.0}, {"ticker": "MSFT", "weight": 15.0}]

    Args:
        asset_class: Key from ASSET_UNIVERSE (e.g., "equity_large_cap")
        target_weight: Total percentage to allocate to this class (e.g., 30.0)
        max_assets: Maximum number of individual assets to pick from this class

    Returns:
        List[dict]: Selected assets with individual weights
    """

    # Get all available assets in this class
    available = ASSET_UNIVERSE.get(asset_class, [])

    if not available:
        # If asset class not found, return empty list
        return []

    # Take the top N assets (they're already ordered by preference in the list)
    selected = available[:max_assets]

    # Distribute the target weight equally among selected assets
    # Example: target_weight=30, 2 assets → 15% each
    weight_per_asset = round(target_weight / len(selected), 1)

    # Build the result list
    result = []
    for ticker, name, expected_return, volatility in selected:
        result.append({
            "ticker": ticker,                 # Stock symbol
            "asset_class": asset_class,       # Category name
            "weight": weight_per_asset,       # Percentage allocation
            "expected_return": expected_return,  # Historical avg return
            "volatility": volatility,         # Historical avg volatility
        })

    return result


def calculate_portfolio_metrics(allocations: List[dict]) -> Tuple[float, float]:
    """
    Calculate aggregate portfolio metrics from individual allocations.

    Uses a simplified weighted average approach:
      - Expected Return = sum of (weight * asset_return) for all assets
      - Portfolio Risk = sum of (weight * asset_volatility) for all assets
        (Note: this is simplified — real portfolio risk uses covariance matrix)

    Args:
        allocations: List of allocation dicts with weight, expected_return, volatility

    Returns:
        Tuple[float, float]: (expected_annual_return_%, portfolio_risk_%)
    """

    total_return = 0.0  # Accumulator for weighted returns
    total_risk = 0.0    # Accumulator for weighted risk

    for alloc in allocations:
        # Convert weight from percentage (25.0) to decimal (0.25)
        weight_decimal = alloc["weight"] / 100.0

        # Weighted return contribution
        total_return += weight_decimal * alloc["expected_return"]

        # Weighted risk contribution (simplified — ignores correlation)
        total_risk += weight_decimal * alloc["volatility"]

    # Convert back to percentage and round
    return round(total_return * 100, 2), round(total_risk * 100, 2)


def generate_portfolio(
    user_id: int,
    risk_level: str,
    db: Session,
    investment_amount: Optional[float] = None,
) -> Portfolio:
    """
    Generate a complete portfolio recommendation and save it to the database.

    This is the main function called by the API endpoint. It:
      1. Looks up the allocation template for the risk level
      2. Selects specific assets for each asset class
      3. Calculates portfolio-level metrics
      4. If investment_amount is provided, calculates dollar amounts
      5. Creates Portfolio and Allocation records in the database
      6. Returns the created Portfolio object

    Args:
        user_id: The ID of the user to create the portfolio for
        risk_level: "low", "medium", or "high"
        db: SQLAlchemy database session
        investment_amount: Optional total investment in USD (e.g., 10000.00)
                          If provided, each allocation gets a dollar_amount field

    Returns:
        Portfolio: The newly created portfolio ORM object with allocations
    """

    # Step 1: Get the allocation template for this risk level
    template = ALLOCATION_TEMPLATES.get(risk_level, ALLOCATION_TEMPLATES["medium"])

    # Step 2: For each asset class in the template, select specific assets
    all_allocations = []  # Will hold all individual asset allocations

    for asset_class, class_weight in template["allocations"].items():
        # Select 2 assets from each class and distribute the weight
        class_assets = select_assets_for_class(
            asset_class=asset_class,
            target_weight=class_weight,
            max_assets=2,  # Pick top 2 from each category
        )
        all_allocations.extend(class_assets)  # Add to the master list

    # Step 3: Calculate aggregate portfolio metrics
    expected_return, risk_metric = calculate_portfolio_metrics(all_allocations)

    # Step 4: Create the Portfolio record in the database
    # Now includes investment_amount for dollar-amount tracking
    portfolio = Portfolio(
        user_id=user_id,                        # Which user owns this
        portfolio_name=template["name"],        # e.g., "Balanced Growth"
        expected_return=expected_return,         # e.g., 10.5%
        risk_metric=risk_metric,                # e.g., 18.2%
        investment_amount=investment_amount,     # e.g., 10000.00 (or None)
    )
    db.add(portfolio)       # Stage the portfolio for insertion
    db.flush()              # Send to DB to generate the portfolio.id (but don't commit yet)

    # Step 5: Create Allocation records for each asset in the portfolio
    for alloc in all_allocations:
        # Calculate dollar amount if investment_amount is provided
        # Formula: dollar_amount = (weight% / 100) * total_investment
        # Example: (25.0 / 100) * 10000 = $2,500
        dollar_amount = None
        if investment_amount is not None:
            dollar_amount = round((alloc["weight"] / 100.0) * investment_amount, 2)

        allocation = Allocation(
            portfolio_id=portfolio.id,           # Link to the portfolio we just created
            ticker=alloc["ticker"],              # Stock symbol
            asset_class=alloc["asset_class"],    # Category
            weight=alloc["weight"],              # Percentage
            dollar_amount=dollar_amount,         # Dollar value (or None)
        )
        db.add(allocation)  # Stage each allocation for insertion

    # Step 6: Commit all changes to the database at once
    # This is an "atomic" operation — either ALL records are saved, or NONE
    db.commit()

    # Step 7: Refresh the portfolio object to load the allocations relationship
    db.refresh(portfolio)

    return portfolio  # Return the complete portfolio with allocations loaded
