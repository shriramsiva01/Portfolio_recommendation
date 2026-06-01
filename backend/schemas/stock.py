# ============================================================
# backend/schemas/stock.py — Stock Data & Prediction Schemas
# ============================================================
# Defines the shape of stock market data, ML predictions,
# and AI-generated insights returned by the API.
# ============================================================

from pydantic import BaseModel, Field          # Base class & field validation
from typing import List, Optional, Dict        # Type hints
from datetime import date, datetime            # Date types


class StockInfoResponse(BaseModel):
    """
    Schema for current stock information.

    Returns the latest snapshot of a stock including current price,
    daily change, and basic metadata. This is what users see when
    they search for a ticker on the Market Data page.
    """

    ticker: str                                 # Stock symbol (e.g., "AAPL")
    company_name: str                           # Full company name (e.g., "Apple Inc.")
    current_price: float                        # Latest trading price in USD
    previous_close: float                       # Yesterday's closing price
    change: float                               # Price change (current - previous)
    change_percent: float                       # Percentage change
    day_high: float                             # Today's highest price
    day_low: float                              # Today's lowest price
    volume: int                                 # Number of shares traded today
    market_cap: Optional[float] = None          # Total market capitalization
    fifty_two_week_high: Optional[float] = None # 52-week high price
    fifty_two_week_low: Optional[float] = None  # 52-week low price


class StockPricePoint(BaseModel):
    """
    Schema for a single historical price data point.

    Represents one day of OHLCV (Open, High, Low, Close, Volume) data.
    Used as items in the StockHistoryResponse.prices list.
    """

    date: str                                   # Trading date as string (e.g., "2024-01-15")
    open: float                                 # Opening price
    high: float                                 # Day's highest price
    low: float                                  # Day's lowest price
    close: float                                # Closing price
    volume: int                                 # Shares traded


class StockHistoryResponse(BaseModel):
    """
    Schema for historical stock price data.

    Returns a list of daily price points for charting.
    The frontend uses this to draw candlestick and line charts.
    """

    ticker: str                                 # Stock symbol
    period: str                                 # Time period requested (e.g., "1mo", "1y")
    prices: List[StockPricePoint]               # List of daily OHLCV data points


class PredictionResponse(BaseModel):
    """
    Schema for ML model prediction results.

    After the ML model analyzes technical indicators, it returns
    a trend prediction with a confidence score.
    """

    ticker: str                                 # Stock symbol that was analyzed
    prediction_date: str                        # Date the prediction was made
    trend: str                                  # Predicted direction: "up", "down", "neutral"
    confidence: float = Field(
        ...,
        ge=0.0,                                 # Minimum confidence is 0% (no idea)
        le=1.0,                                 # Maximum confidence is 100% (very sure)
        description="Model confidence (0.0 to 1.0)",
    )
    model_version: str = "v1.0"                 # Which model version made this prediction


class InsightResponse(BaseModel):
    """
    Schema for AI-generated investment insights.

    Provides a structured analysis of a stock or portfolio,
    including a summary, key metrics, and recommendations.
    """

    ticker: Optional[str] = None                # Stock symbol (None for portfolio insights)
    portfolio_id: Optional[int] = None          # Portfolio ID (None for stock insights)
    summary: str                                # Brief analysis summary
    key_metrics: Dict[str, float]               # Important metrics (e.g., {"PE_Ratio": 28.5})
    recommendation: str                         # Action suggestion (e.g., "Hold", "Consider buying")
    risk_factors: List[str]                      # List of risk factors to consider
    generated_at: datetime                       # When this insight was generated
