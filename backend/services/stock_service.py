# ============================================================
# backend/services/stock_service.py — Stock Data Service
# ============================================================
# This module handles fetching stock market data from yfinance
# and caching it in the database to avoid excessive API calls.
#
# yfinance is a Python library that fetches stock data from
# Yahoo Finance. It provides real-time prices, historical data,
# and company information — all for free.
#
# WHY CACHE?
#   - yfinance has rate limits (too many requests = temporary ban)
#   - Historical data doesn't change — no need to re-fetch
#   - Caching makes our app much faster for repeated lookups
# ============================================================

import yfinance as yf                                        # Yahoo Finance API wrapper
import pandas as pd                                          # DataFrame for data manipulation
from datetime import datetime, timedelta, date               # Date utilities
from sqlalchemy.orm import Session                           # Database session type hint
from backend.models.stock import StockCache                  # Stock cache ORM model
from typing import Dict, List, Optional                      # Type hints


def get_stock_info(ticker: str) -> Dict:
    """
    Fetch current stock information from yfinance.

    Uses the yf.Ticker object to get the latest stock snapshot
    including current price, daily change, market cap, etc.

    Args:
        ticker: Stock symbol (e.g., "AAPL", "MSFT", "GOOGL")

    Returns:
        Dict: Stock information dictionary with current price, change, etc.

    Example return:
        {
            "ticker": "AAPL",
            "company_name": "Apple Inc.",
            "current_price": 178.50,
            "change": 2.30,
            ...
        }
    """

    # Create a Ticker object — this is yfinance's main interface
    # It doesn't fetch data yet — data is fetched lazily when you access properties
    stock = yf.Ticker(ticker)

    # .info returns a dictionary with 100+ fields about the stock
    # We extract only the fields we need
    info = stock.info

    # Get the current price — yfinance sometimes uses different keys
    # so we try 'currentPrice' first, then fall back to 'regularMarketPrice'
    current_price = info.get("currentPrice", info.get("regularMarketPrice", 0))

    # Previous close is yesterday's closing price
    previous_close = info.get("previousClose", info.get("regularMarketPreviousClose", 0))

    # Calculate price change and percentage change
    change = round(current_price - previous_close, 2) if current_price and previous_close else 0
    change_pct = round((change / previous_close) * 100, 2) if previous_close else 0

    # Build and return the response dictionary
    return {
        "ticker": ticker.upper(),                                   # Ensure uppercase
        "company_name": info.get("longName", info.get("shortName", ticker)),  # Company name
        "current_price": round(current_price, 2),                   # Latest price
        "previous_close": round(previous_close, 2),                 # Yesterday's close
        "change": change,                                           # Price change in $
        "change_percent": change_pct,                               # Price change in %
        "day_high": round(info.get("dayHigh", 0), 2),             # Today's high
        "day_low": round(info.get("dayLow", 0), 2),               # Today's low
        "volume": info.get("volume", 0),                           # Shares traded
        "market_cap": info.get("marketCap", None),                 # Total market cap
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh", None), # 52-week high
        "fifty_two_week_low": info.get("fiftyTwoWeekLow", None),  # 52-week low
    }


def get_stock_history(
    ticker: str,
    period: str = "1mo",
    db: Optional[Session] = None,
) -> Dict:
    """
    Fetch historical stock price data, using cache when available.

    First checks the database cache. If cached data is fresh (fetched
    today), returns it. Otherwise, fetches from yfinance and updates cache.

    Args:
        ticker: Stock symbol (e.g., "AAPL")
        period: Time period — "1mo", "3mo", "6mo", "1y", "2y", "5y"
        db: Optional database session for caching

    Returns:
        Dict: {
            "ticker": "AAPL",
            "period": "1mo",
            "prices": [{"date": "2024-01-15", "open": 180.0, ...}, ...]
        }
    """

    # Step 1: Try to load from cache (if db session provided)
    if db:
        cached_data = _load_from_cache(ticker, period, db)
        if cached_data:
            return cached_data  # Cache hit! Return cached data

    # Step 2: Cache miss — fetch fresh data from yfinance
    stock = yf.Ticker(ticker)

    # .history() returns a pandas DataFrame with OHLCV columns
    # period="1mo" means "get the last 1 month of daily data"
    history_df = stock.history(period=period)

    # Step 3: Convert DataFrame to a list of dictionaries
    # Each dict represents one trading day
    prices = []
    for index, row in history_df.iterrows():
        prices.append({
            "date": index.strftime("%Y-%m-%d"),      # Convert Timestamp to string
            "open": round(float(row["Open"]), 2),     # Opening price
            "high": round(float(row["High"]), 2),     # Day's high
            "low": round(float(row["Low"]), 2),       # Day's low
            "close": round(float(row["Close"]), 2),   # Closing price
            "volume": int(row["Volume"]),              # Shares traded
        })

    # Step 4: Save to cache for future requests (if db session provided)
    if db and prices:
        _save_to_cache(ticker, prices, db)

    # Step 5: Return the formatted response
    return {
        "ticker": ticker.upper(),
        "period": period,
        "prices": prices,
    }


def get_market_overview() -> List[Dict]:
    """
    Get a quick overview of major market indices.

    Fetches current data for key indices that represent
    the overall market health:
      - S&P 500 (^GSPC) — top 500 US companies
      - NASDAQ Composite (^IXIC) — tech-heavy index
      - Dow Jones (^DJI) — 30 large US companies

    Returns:
        List[Dict]: List of index information dictionaries
    """

    # Major market indices — the "^" prefix indicates an index (not a stock)
    indices = [
        ("^GSPC", "S&P 500"),          # Broad US market
        ("^IXIC", "NASDAQ Composite"), # Tech-heavy
        ("^DJI", "Dow Jones"),         # Blue-chip
    ]

    overview = []  # Will hold info for each index

    for symbol, name in indices:
        try:
            # Fetch data for this index
            ticker = yf.Ticker(symbol)
            info = ticker.info

            # Extract current price and calculate change
            current = info.get("regularMarketPrice", info.get("previousClose", 0))
            prev_close = info.get("previousClose", info.get("regularMarketPreviousClose", 0))
            change = round(current - prev_close, 2) if current and prev_close else 0
            change_pct = round((change / prev_close) * 100, 2) if prev_close else 0

            overview.append({
                "symbol": symbol,
                "name": name,
                "price": round(current, 2),
                "change": change,
                "change_percent": change_pct,
            })
        except Exception:
            # If fetching fails for one index, skip it and continue
            # This prevents one bad response from breaking the entire overview
            overview.append({
                "symbol": symbol,
                "name": name,
                "price": 0,
                "change": 0,
                "change_percent": 0,
            })

    return overview


# ============================================================
# PRIVATE HELPER FUNCTIONS (prefixed with _ by Python convention)
# ============================================================


def _load_from_cache(ticker: str, period: str, db: Session) -> Optional[Dict]:
    """
    Try to load stock history from the database cache.

    Returns cached data only if it was fetched today (fresh enough).
    If cache is stale or missing, returns None so we fetch fresh data.

    Args:
        ticker: Stock symbol
        period: Time period (used in response, not for cache lookup)
        db: Database session

    Returns:
        Optional[Dict]: Cached data or None if cache miss
    """

    # Calculate the date threshold — we consider cache valid for 1 day
    today = date.today()

    # Query the cache for this ticker, where data was fetched today
    cached_rows = (
        db.query(StockCache)                           # SELECT * FROM stock_cache
        .filter(StockCache.ticker == ticker.upper())   # WHERE ticker = 'AAPL'
        .filter(StockCache.fetched_at >= datetime.combine(today, datetime.min.time()))  # AND fetched_at >= today
        .order_by(StockCache.date.desc())              # ORDER BY date DESC
        .all()                                         # Execute query → list of rows
    )

    if not cached_rows:
        return None  # No fresh cache found

    # Convert cached rows back to the response format
    prices = []
    for row in reversed(cached_rows):  # Reverse to get chronological order
        prices.append({
            "date": row.date.strftime("%Y-%m-%d"),
            "open": row.open_price,
            "high": row.high_price,
            "low": row.low_price,
            "close": row.close_price,
            "volume": row.volume,
        })

    return {
        "ticker": ticker.upper(),
        "period": period,
        "prices": prices,
    }


def _save_to_cache(ticker: str, prices: List[Dict], db: Session) -> None:
    """
    Save fetched stock data to the database cache.

    Inserts new rows or updates existing ones for the given ticker.

    Args:
        ticker: Stock symbol
        prices: List of price data dictionaries
        db: Database session
    """

    for price_point in prices:
        # Create a StockCache record for each day's data
        cache_entry = StockCache(
            ticker=ticker.upper(),
            date=datetime.strptime(price_point["date"], "%Y-%m-%d").date(),
            open_price=price_point["open"],
            close_price=price_point["close"],
            high_price=price_point["high"],
            low_price=price_point["low"],
            volume=price_point["volume"],
        )
        # merge() = INSERT if not exists, UPDATE if exists (upsert)
        db.merge(cache_entry)

    # Commit all cache entries at once
    db.commit()
