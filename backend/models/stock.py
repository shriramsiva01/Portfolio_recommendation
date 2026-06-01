# ============================================================
# backend/models/stock.py — StockCache & Prediction Models
# ============================================================
# Two models defined here:
#   1. StockCache  — caches stock data fetched from yfinance
#                    to avoid hitting the API repeatedly
#   2. Prediction  — stores ML model predictions for stock trends
# ============================================================

from sqlalchemy import Column, Integer, String, Float, DateTime, Date  # Column types
from datetime import datetime                                           # For timestamps
from backend.database import Base                                       # ORM base class


class StockCache(Base):
    """
    Caches historical stock price data fetched from yfinance.

    Why cache?
      - yfinance has rate limits — too many requests get blocked
      - Fetching the same data repeatedly wastes time and bandwidth
      - Cached data allows faster page loads in the frontend

    We store OHLCV data (Open, High, Low, Close, Volume) for each
    trading day. The 'fetched_at' column tracks when we last refreshed
    this data, so we can decide when to re-fetch.

    Table name: 'stock_cache'
    """

    __tablename__ = "stock_cache"

    # ---- Primary Key ----
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ---- Stock Identification ----
    ticker = Column(
        String(20),                  # Stock symbol, e.g., "AAPL"
        nullable=False,              # Required
        index=True,                  # Index for fast lookups by ticker
    )

    date = Column(
        Date,                        # Trading date (no time component needed)
        nullable=False,              # Required — every price row has a date
    )

    # ---- OHLCV Data ----
    # OHLCV stands for Open, High, Low, Close, Volume — the standard
    # format for stock market price data.
    open_price = Column(
        Float,                       # Opening price when the market opened that day
        nullable=True,               # Nullable in case data is incomplete
    )

    close_price = Column(
        Float,                       # Closing price when the market closed that day
        nullable=True,               # This is the most commonly used price
    )

    high_price = Column(
        Float,                       # Highest price reached during the day
        nullable=True,
    )

    low_price = Column(
        Float,                       # Lowest price reached during the day
        nullable=True,
    )

    volume = Column(
        Integer,                     # Number of shares traded that day
        nullable=True,               # Sometimes volume data is unavailable
    )

    # ---- Metadata ----
    fetched_at = Column(
        DateTime,                    # When this data was fetched from yfinance
        default=datetime.utcnow,     # Auto-set on creation
        nullable=False,
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<StockCache(ticker='{self.ticker}', date={self.date}, close={self.close_price})>"


class Prediction(Base):
    """
    Stores ML model predictions for stock price trends.

    After the ML model analyzes technical indicators for a stock,
    it predicts whether the price will go up, down, or stay neutral.
    We store these predictions for historical tracking and display.

    Table name: 'predictions'
    """

    __tablename__ = "predictions"

    # ---- Primary Key ----
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ---- Prediction Details ----
    ticker = Column(
        String(20),                  # Stock symbol being predicted
        nullable=False,
        index=True,                  # Index for fast lookups
    )

    prediction_date = Column(
        Date,                        # Date when the prediction was made
        nullable=False,
    )

    trend = Column(
        String(20),                  # Predicted direction: "up", "down", or "neutral"
        nullable=False,              # Must have a prediction
    )

    confidence = Column(
        Float,                       # Model's confidence in its prediction (0.0 to 1.0)
        nullable=False,              # Must have a confidence score
    )

    model_version = Column(
        String(20),                  # Version of the ML model used, e.g., "v1.0"
        nullable=True,               # Optional — helps track which model made which prediction
        default="v1.0",
    )

    # ---- Timestamps ----
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Prediction(ticker='{self.ticker}', trend='{self.trend}', confidence={self.confidence})>"
