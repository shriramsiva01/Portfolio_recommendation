# ============================================================
# backend/models/portfolio.py — Portfolio & Allocation Models
# ============================================================
# Two models defined here:
#   1. Portfolio — a recommended investment portfolio tied to a user
#   2. Allocation — individual stock/asset positions within a portfolio
#
# Relationship: User → has many → Portfolios → has many → Allocations
# ============================================================

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey  # Column types
from sqlalchemy.orm import relationship                                       # Table relationships
from datetime import datetime                                                 # For timestamps
from backend.database import Base                                             # ORM base class


class Portfolio(Base):
    """
    Represents a recommended investment portfolio for a user.

    A portfolio is generated based on the user's risk profile and contains
    aggregate metrics like expected return and risk. Each portfolio has
    multiple Allocation records that detail the specific stock/asset breakdown.

    Table name: 'portfolios'
    """

    __tablename__ = "portfolios"

    # ---- Primary Key ----
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        index=True,
    )

    # ---- Foreign Key ----
    # Links this portfolio to a specific user.
    # ForeignKey("users.id") creates a reference to the 'id' column in the 'users' table.
    # This enforces referential integrity — you can't create a portfolio for a non-existent user.
    user_id = Column(
        Integer,                       # Same type as users.id
        ForeignKey("users.id"),        # References the id column in the users table
        nullable=False,                # Every portfolio must belong to a user
        index=True,                    # Index for fast "get all portfolios for user X" queries
    )

    # ---- Portfolio Details ----
    portfolio_name = Column(
        String(100),                   # Descriptive name like "Conservative Growth" or "Aggressive Tech"
        nullable=False,                # Must have a name
    )

    expected_return = Column(
        Float,                         # Projected annual return as a percentage (e.g., 8.5)
        nullable=True,                 # May not be calculated immediately
    )

    risk_metric = Column(
        Float,                         # Portfolio risk measured as standard deviation of returns
        nullable=True,                 # May not be calculated immediately
    )

    # ---- Investment Amount ----
    # The total dollar amount the user invested in this portfolio.
    # Used to calculate how many dollars go to each allocation.
    # Example: $10,000 total with 25% AAPL = $2,500 in AAPL
    investment_amount = Column(
        Float,                         # Dollar amount (e.g., 10000.00)
        nullable=True,                 # May be None if user didn't specify an amount
        default=None,
    )

    # ---- Timestamps ----
    created_at = Column(
        DateTime,
        default=datetime.utcnow,       # Auto-set when the portfolio is generated
        nullable=False,
    )

    # ---- Relationships ----
    # back_populates creates a two-way link:
    #   portfolio.user → the User who owns this portfolio
    #   user.portfolios → list of all portfolios for that user
    user = relationship(
        "User",                         # Related model class
        back_populates="portfolios",    # The attribute on User that holds the list of portfolios
    )

    # A portfolio contains many allocations (individual stock positions)
    allocations = relationship(
        "Allocation",                   # Related model class
        back_populates="portfolio",     # Allocation.portfolio points back here
        cascade="all, delete-orphan",   # Delete allocations when portfolio is deleted
        lazy="selectin",               # Load allocations eagerly with the portfolio
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Portfolio(id={self.id}, name='{self.portfolio_name}', user_id={self.user_id})>"


class Allocation(Base):
    """
    Represents a single asset/stock position within a portfolio.

    For example, if a portfolio recommends:
      - 40% AAPL (equity)
      - 30% BND (bond)
      - 30% GLD (gold)
    Then there would be 3 Allocation rows, each with its ticker, asset_class, and weight.

    Table name: 'allocations'
    """

    __tablename__ = "allocations"

    # ---- Primary Key ----
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        index=True,
    )

    # ---- Foreign Key ----
    # Links this allocation to a specific portfolio
    portfolio_id = Column(
        Integer,
        ForeignKey("portfolios.id"),    # References the id column in the portfolios table
        nullable=False,                 # Every allocation belongs to a portfolio
        index=True,                     # Index for fast lookups
    )

    # ---- Allocation Details ----
    ticker = Column(
        String(20),                     # Stock symbol, e.g., "AAPL", "MSFT", "GLD"
        nullable=False,                 # Must specify which stock/asset
    )

    asset_class = Column(
        String(50),                     # Category: "equity", "bond", "gold", "etf", "crypto"
        nullable=False,                 # Must specify the asset type
    )

    weight = Column(
        Float,                          # Percentage of portfolio, e.g., 25.0 means 25%
        nullable=False,                 # Must specify how much to allocate
    )

    # ---- Dollar Amount ----
    # The actual dollar value allocated to this asset.
    # Calculated as: (weight / 100) * portfolio.investment_amount
    # Example: weight=25.0, investment=$10,000 → dollar_amount=$2,500
    dollar_amount = Column(
        Float,                          # Dollar value (e.g., 2500.00)
        nullable=True,                  # Null if no investment amount was specified
        default=None,
    )

    # ---- Relationships ----
    portfolio = relationship(
        "Portfolio",                    # Related model class
        back_populates="allocations",   # Portfolio.allocations points to this
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Allocation(ticker='{self.ticker}', weight={self.weight}%, portfolio_id={self.portfolio_id})>"
