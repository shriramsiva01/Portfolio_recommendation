# ============================================================
# backend/utils/helpers.py — Shared Utility Functions
# ============================================================
# Contains reusable helper functions used across the application.
# These are small, focused functions that don't belong to any
# specific service but are needed in multiple places.
# ============================================================

from datetime import datetime, date        # Date/time handling
from typing import Optional                 # Type hints


def format_currency(amount: float, symbol: str = "$") -> str:
    """
    Format a number as a currency string with commas and 2 decimal places.

    Examples:
        format_currency(1234567.89)     → "$1,234,567.89"
        format_currency(1234567.89, "₹") → "₹1,234,567.89"

    Args:
        amount: The numeric amount to format
        symbol: Currency symbol to prepend (default: "$")

    Returns:
        str: Formatted currency string
    """
    # f-string formatting:
    #   :,.2f means: use commas as thousands separator, 2 decimal places, float format
    return f"{symbol}{amount:,.2f}"


def format_large_number(number: float) -> str:
    """
    Format a large number into a human-readable string with suffixes.

    Examples:
        format_large_number(1500000000)  → "1.50B"    (billions)
        format_large_number(2500000)     → "2.50M"    (millions)
        format_large_number(1500)        → "1.50K"    (thousands)
        format_large_number(500)         → "500"      (no suffix)

    Args:
        number: The number to format

    Returns:
        str: Formatted string with appropriate suffix
    """
    if number >= 1e12:                              # Trillions
        return f"{number / 1e12:.2f}T"
    elif number >= 1e9:                             # Billions
        return f"{number / 1e9:.2f}B"
    elif number >= 1e6:                             # Millions
        return f"{number / 1e6:.2f}M"
    elif number >= 1e3:                             # Thousands
        return f"{number / 1e3:.2f}K"
    else:
        return str(int(number))                     # No suffix needed


def format_percentage(value: float, decimal_places: int = 2) -> str:
    """
    Format a number as a percentage string.

    Examples:
        format_percentage(0.1523)   → "+15.23%"
        format_percentage(-0.0315)  → "-3.15%"
        format_percentage(0.0)      → "0.00%"

    Args:
        value: The decimal value (0.15 = 15%)
        decimal_places: Number of decimal places (default: 2)

    Returns:
        str: Formatted percentage string with +/- prefix
    """
    # Multiply by 100 to convert decimal to percentage
    pct = value * 100

    # Add "+" prefix for positive values
    prefix = "+" if pct > 0 else ""

    return f"{prefix}{pct:.{decimal_places}f}%"


def validate_ticker(ticker: str) -> str:
    """
    Validate and normalize a stock ticker symbol.

    Ensures the ticker is uppercase, stripped of whitespace,
    and contains only valid characters (letters, numbers, dots, hyphens).

    Examples:
        validate_ticker("  aapl  ")    → "AAPL"
        validate_ticker("BTC-USD")     → "BTC-USD"
        validate_ticker("BRK.B")       → "BRK.B"

    Args:
        ticker: Raw ticker string from user input

    Raises:
        ValueError: If ticker is empty or contains invalid characters

    Returns:
        str: Cleaned and uppercase ticker symbol
    """
    # Strip whitespace and convert to uppercase
    cleaned = ticker.strip().upper()

    # Check for empty string
    if not cleaned:
        raise ValueError("Ticker symbol cannot be empty")

    # Check for valid characters (letters, numbers, dots, hyphens, carets)
    # ^ is used for indices like ^GSPC (S&P 500)
    valid_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-^")
    if not all(char in valid_chars for char in cleaned):
        raise ValueError(f"Ticker '{cleaned}' contains invalid characters")

    # Check reasonable length (most tickers are 1-6 characters)
    if len(cleaned) > 10:
        raise ValueError(f"Ticker '{cleaned}' is too long (max 10 characters)")

    return cleaned


def parse_date(date_string: str, format: str = "%Y-%m-%d") -> Optional[date]:
    """
    Parse a date string into a date object.

    Args:
        date_string: Date string to parse (e.g., "2024-01-15")
        format: Expected date format (default: YYYY-MM-DD)

    Returns:
        Optional[date]: Parsed date object, or None if parsing fails
    """
    try:
        # strptime() converts a string to a datetime using the given format
        # .date() extracts just the date part (no time)
        return datetime.strptime(date_string, format).date()
    except (ValueError, TypeError):
        # Return None instead of crashing if the date is invalid
        return None


def calculate_sharpe_ratio(
    returns: float,
    risk: float,
    risk_free_rate: float = 0.04,
) -> float:
    """
    Calculate the Sharpe ratio for a portfolio.

    Sharpe Ratio = (Portfolio Return - Risk-Free Rate) / Portfolio Risk

    A higher Sharpe ratio means better risk-adjusted returns:
      - > 1.0: Good
      - > 2.0: Very good
      - > 3.0: Excellent
      - < 0: Losing money relative to risk-free investment

    Args:
        returns: Annual portfolio return (as decimal, e.g., 0.10 for 10%)
        risk: Annual portfolio risk/volatility (as decimal)
        risk_free_rate: Risk-free rate, usually T-bill rate (default: 4%)

    Returns:
        float: Sharpe ratio, rounded to 2 decimal places
    """
    # Avoid division by zero
    if risk == 0:
        return 0.0

    sharpe = (returns - risk_free_rate) / risk
    return round(sharpe, 2)
