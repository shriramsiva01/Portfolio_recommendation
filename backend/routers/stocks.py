# ============================================================
# backend/routers/stocks.py — Stock Market Data API Endpoints
# ============================================================
# Handles real-time stock data fetching, historical price data,
# and market overview. All routes are prefixed with /api/stocks.
# ============================================================

from fastapi import APIRouter, Depends, HTTPException, Query  # FastAPI tools + query params
from sqlalchemy.orm import Session                             # Database session
from backend.database import get_db                            # DB dependency injection
from backend.schemas.stock import (                           # Pydantic schemas
    StockInfoResponse,
    StockHistoryResponse,
)
from backend.services.stock_service import (                  # Stock service functions
    get_stock_info,
    get_stock_history,
    get_market_overview,
)
from backend.utils.helpers import validate_ticker              # Ticker validation utility
from typing import List, Dict                                  # Type hints


# ---- Create the Router ----
router = APIRouter(
    prefix="/api/stocks",     # URL prefix for all stock routes
    tags=["Stocks"],          # Swagger UI grouping
)


# ============================================================
# GET /api/stocks/market-overview — Market overview
# ============================================================
# NOTE: This route MUST be defined BEFORE /{ticker} routes,
# otherwise FastAPI would try to match "market-overview" as a ticker!
@router.get(
    "/market-overview",
    response_model=List[Dict],                    # Returns a list of index info dicts
    summary="Get major market indices overview",
)
def market_overview():
    """
    Get a quick overview of major market indices (S&P 500, NASDAQ, Dow Jones).

    Returns current prices and daily changes for the three major US indices.
    No authentication or parameters required.
    """

    try:
        # Call the stock service to fetch market data
        overview = get_market_overview()
        return overview
    except Exception as e:
        # If yfinance fails, return an error
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch market overview: {str(e)}",
        )


# ============================================================
# GET /api/stocks/{ticker} — Get current stock info
# ============================================================
@router.get(
    "/{ticker}",
    response_model=StockInfoResponse,
    summary="Get current stock information",
)
def stock_info(
    ticker: str,                                  # From URL path (e.g., "AAPL")
):
    """
    Fetch real-time stock information for a given ticker symbol.

    Returns current price, daily change, volume, market cap, and 52-week range.

    **Example:** `GET /api/stocks/AAPL`
    """

    try:
        # Step 1: Validate and normalize the ticker symbol
        clean_ticker = validate_ticker(ticker)
    except ValueError as e:
        # If ticker is invalid, return 400 error
        raise HTTPException(
            status_code=400,
            detail=str(e),
        )

    try:
        # Step 2: Fetch stock info from yfinance
        info = get_stock_info(clean_ticker)
        return info
    except Exception as e:
        # If yfinance fails (e.g., invalid ticker, network error)
        raise HTTPException(
            status_code=404,
            detail=f"Could not fetch data for ticker '{clean_ticker}': {str(e)}",
        )


# ============================================================
# GET /api/stocks/{ticker}/history — Get historical price data
# ============================================================
@router.get(
    "/{ticker}/history",
    response_model=StockHistoryResponse,
    summary="Get historical price data",
)
def stock_history(
    ticker: str,                                   # From URL path
    period: str = Query(                           # Query parameter with validation
        default="1mo",                              # Default value if not provided
        description="Time period: 1mo, 3mo, 6mo, 1y, 2y, 5y",
        regex="^(1mo|3mo|6mo|1y|2y|5y)$",         # Only allow specific values
    ),
    db: Session = Depends(get_db),                 # DB session for caching
):
    """
    Fetch historical OHLCV price data for a stock.

    Data is cached in the database to avoid excessive yfinance API calls.
    Returns daily Open, High, Low, Close, Volume data for the specified period.

    **Query Parameters:**
    - `period`: Time range — `1mo`, `3mo`, `6mo`, `1y`, `2y`, or `5y`

    **Example:** `GET /api/stocks/AAPL/history?period=3mo`
    """

    try:
        clean_ticker = validate_ticker(ticker)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        # Fetch history with caching support
        history = get_stock_history(clean_ticker, period=period, db=db)
        return history
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"Could not fetch history for '{clean_ticker}': {str(e)}",
        )
