# ============================================================
# backend/services/insight_generator.py — AI-Generated Investment Insights
# ============================================================
# This module generates investment insights for stocks and portfolios.
#
# Since we're not using a paid AI API (like OpenAI/Gemini), we use
# a RULE-BASED approach that analyzes real stock data and generates
# structured insights based on financial metrics and heuristics.
#
# In a real production system, you could replace the rule-based logic
# with calls to an LLM API for more natural language insights.
# ============================================================

import yfinance as yf                                     # For fetching stock metrics
from datetime import datetime                              # For timestamps
from typing import Dict, List, Optional                    # Type hints
from sqlalchemy.orm import Session                         # Database session
from backend.models.portfolio import Portfolio, Allocation # ORM models


def generate_stock_insight(ticker: str) -> Dict:
    """
    Generate an AI-style analysis for a single stock.

    Analyzes the stock's financial metrics (P/E ratio, market cap,
    52-week performance) and generates structured recommendations.

    Args:
        ticker: Stock symbol (e.g., "AAPL")

    Returns:
        Dict: Structured insight with summary, metrics, recommendation, and risks
    """

    # Step 1: Fetch stock data from yfinance
    stock = yf.Ticker(ticker)
    info = stock.info

    # Step 2: Extract key financial metrics
    # .get() provides a default value if the metric is unavailable
    pe_ratio = info.get("trailingPE", None)              # Price-to-Earnings ratio
    market_cap = info.get("marketCap", 0)                 # Total market capitalization
    dividend_yield = info.get("dividendYield", 0) or 0    # Annual dividend / price
    beta = info.get("beta", 1.0)                          # Volatility vs. market (1.0 = same as market)
    week_52_high = info.get("fiftyTwoWeekHigh", 0)       # 52-week high price
    week_52_low = info.get("fiftyTwoWeekLow", 0)         # 52-week low price
    current_price = info.get("currentPrice", info.get("regularMarketPrice", 0))
    company_name = info.get("longName", ticker)            # Full company name

    # Step 3: Build the key_metrics dictionary
    # Only include metrics that are available (not None)
    key_metrics = {}

    if pe_ratio is not None:
        key_metrics["PE_Ratio"] = round(pe_ratio, 2)

    if market_cap:
        # Convert market cap to billions for readability
        key_metrics["Market_Cap_B"] = round(market_cap / 1e9, 2)

    if dividend_yield:
        # Convert to percentage
        key_metrics["Dividend_Yield_%"] = round(dividend_yield * 100, 2)

    if beta:
        key_metrics["Beta"] = round(beta, 2)

    # Calculate how far current price is from 52-week high (as percentage)
    if week_52_high and current_price:
        pct_from_high = round(((week_52_high - current_price) / week_52_high) * 100, 2)
        key_metrics["Pct_Below_52W_High"] = pct_from_high

    # Step 4: Generate recommendation based on metrics
    recommendation = _generate_recommendation(pe_ratio, beta, dividend_yield, current_price, week_52_high, week_52_low)

    # Step 5: Identify risk factors
    risk_factors = _identify_risk_factors(pe_ratio, beta, market_cap, dividend_yield)

    # Step 6: Generate summary text
    summary = _generate_summary(company_name, ticker, pe_ratio, beta, current_price, week_52_high)

    # Step 7: Return the complete insight
    return {
        "ticker": ticker.upper(),
        "portfolio_id": None,                    # This is a stock insight, not portfolio
        "summary": summary,
        "key_metrics": key_metrics,
        "recommendation": recommendation,
        "risk_factors": risk_factors,
        "generated_at": datetime.utcnow(),       # Timestamp of generation
    }


def generate_portfolio_insight(portfolio_id: int, db: Session) -> Dict:
    """
    Generate an AI-style analysis for an entire portfolio.

    Analyzes the portfolio's diversification, risk profile, and
    individual holdings to generate portfolio-level insights.

    Args:
        portfolio_id: Database ID of the portfolio to analyze
        db: SQLAlchemy database session

    Returns:
        Dict: Portfolio-level insight with metrics and recommendations
    """

    # Step 1: Load the portfolio and its allocations from the database
    portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()

    if not portfolio:
        # Return an error insight if portfolio not found
        return {
            "ticker": None,
            "portfolio_id": portfolio_id,
            "summary": "Portfolio not found.",
            "key_metrics": {},
            "recommendation": "Please check the portfolio ID.",
            "risk_factors": ["Portfolio does not exist in the database."],
            "generated_at": datetime.utcnow(),
        }

    # Step 2: Analyze portfolio composition
    allocations = portfolio.allocations

    # Count how many unique asset classes are in the portfolio
    asset_classes = set(a.asset_class for a in allocations)
    num_holdings = len(allocations)
    num_classes = len(asset_classes)

    # Calculate the largest single holding (concentration risk)
    max_weight = max(a.weight for a in allocations) if allocations else 0
    max_ticker = next((a.ticker for a in allocations if a.weight == max_weight), "N/A")

    # Step 3: Build metrics
    key_metrics = {
        "Total_Holdings": float(num_holdings),
        "Asset_Classes": float(num_classes),
        "Expected_Return_%": portfolio.expected_return or 0,
        "Risk_Metric_%": portfolio.risk_metric or 0,
        "Max_Single_Position_%": max_weight,
    }

    # Step 4: Assess diversification quality
    if num_classes >= 4:
        diversification = "well-diversified across multiple asset classes"
    elif num_classes >= 2:
        diversification = "moderately diversified"
    else:
        diversification = "concentrated in a single asset class — consider diversifying"

    # Step 5: Generate summary
    summary = (
        f"Portfolio '{portfolio.portfolio_name}' contains {num_holdings} holdings "
        f"across {num_classes} asset classes. The portfolio is {diversification}. "
        f"Expected annual return is {portfolio.expected_return:.1f}% with "
        f"a risk metric of {portfolio.risk_metric:.1f}%."
    )

    # Step 6: Generate recommendation
    if portfolio.risk_metric and portfolio.expected_return:
        # Sharpe-like ratio (simplified — no risk-free rate)
        return_risk_ratio = portfolio.expected_return / portfolio.risk_metric
        if return_risk_ratio > 0.6:
            recommendation = "Good risk-adjusted returns. Consider maintaining current allocation."
        elif return_risk_ratio > 0.4:
            recommendation = "Moderate risk-adjusted returns. Consider slight rebalancing."
        else:
            recommendation = "Low risk-adjusted returns. Consider reviewing allocation strategy."
    else:
        recommendation = "Insufficient data to generate recommendation."

    # Step 7: Identify portfolio-level risks
    risk_factors = []

    if max_weight > 20:
        risk_factors.append(f"Concentration risk: {max_ticker} accounts for {max_weight}% of portfolio")

    if num_classes < 3:
        risk_factors.append("Limited diversification across asset classes")

    if portfolio.risk_metric and portfolio.risk_metric > 25:
        risk_factors.append("High overall portfolio volatility")

    if not risk_factors:
        risk_factors.append("No major risk factors identified")

    return {
        "ticker": None,
        "portfolio_id": portfolio_id,
        "summary": summary,
        "key_metrics": key_metrics,
        "recommendation": recommendation,
        "risk_factors": risk_factors,
        "generated_at": datetime.utcnow(),
    }


# ============================================================
# PRIVATE HELPER FUNCTIONS
# ============================================================


def _generate_recommendation(
    pe_ratio: Optional[float],
    beta: float,
    dividend_yield: float,
    current_price: float,
    week_52_high: float,
    week_52_low: float,
) -> str:
    """
    Generate a buy/hold/sell recommendation based on financial metrics.

    This is a simplified rule-based system. In production, you'd use
    more sophisticated models or AI APIs.

    Args:
        pe_ratio: Price-to-Earnings ratio (lower = cheaper)
        beta: Volatility measure (1.0 = market average)
        dividend_yield: Annual dividend percentage
        current_price: Current stock price
        week_52_high: 52-week high price
        week_52_low: 52-week low price

    Returns:
        str: Recommendation text
    """

    signals = []  # Collect positive and negative signals

    # P/E Ratio analysis
    if pe_ratio is not None:
        if pe_ratio < 15:
            signals.append("positive")   # Low P/E = potentially undervalued
        elif pe_ratio > 35:
            signals.append("negative")   # High P/E = potentially overvalued

    # 52-week position analysis
    if current_price and week_52_high and week_52_low:
        # Calculate where current price sits in the 52-week range (0% = at low, 100% = at high)
        week_range = week_52_high - week_52_low
        if week_range > 0:
            position = (current_price - week_52_low) / week_range
            if position < 0.3:
                signals.append("positive")   # Near 52-week low — potential buying opportunity
            elif position > 0.9:
                signals.append("negative")   # Near 52-week high — might be overextended

    # Dividend analysis
    if dividend_yield > 0.03:
        signals.append("positive")           # >3% dividend is attractive

    # Count positive vs negative signals
    positives = signals.count("positive")
    negatives = signals.count("negative")

    # Generate recommendation text
    if positives > negatives:
        return "Consider buying — multiple positive indicators suggest potential upside."
    elif negatives > positives:
        return "Hold or review — some indicators suggest caution at current levels."
    else:
        return "Hold — mixed signals. Monitor for clearer trend before making changes."


def _identify_risk_factors(
    pe_ratio: Optional[float],
    beta: float,
    market_cap: float,
    dividend_yield: float,
) -> List[str]:
    """
    Identify risk factors for a stock based on its metrics.

    Args:
        pe_ratio: Price-to-Earnings ratio
        beta: Volatility measure
        market_cap: Total market capitalization
        dividend_yield: Annual dividend percentage

    Returns:
        List[str]: List of identified risk factors
    """

    risks = []

    # High P/E ratio risk
    if pe_ratio is not None and pe_ratio > 40:
        risks.append(f"High valuation (P/E: {pe_ratio:.1f}) — stock may be overpriced")

    # High volatility risk
    if beta and beta > 1.5:
        risks.append(f"High volatility (Beta: {beta:.2f}) — price swings larger than market")

    # Small cap risk
    if market_cap and market_cap < 2e9:  # Less than $2 billion
        risks.append("Small-cap stock — higher risk of liquidity issues and price manipulation")

    # No dividend risk (for income-focused investors)
    if not dividend_yield or dividend_yield == 0:
        risks.append("No dividend income — returns depend entirely on price appreciation")

    # If no risks identified, add a generic note
    if not risks:
        risks.append("No major risk factors identified based on current metrics")

    return risks


def _generate_summary(
    company_name: str,
    ticker: str,
    pe_ratio: Optional[float],
    beta: float,
    current_price: float,
    week_52_high: float,
) -> str:
    """
    Generate a natural-language summary of the stock analysis.

    Args:
        company_name: Full company name
        ticker: Stock symbol
        pe_ratio: Price-to-Earnings ratio
        beta: Volatility measure
        current_price: Current stock price
        week_52_high: 52-week high price

    Returns:
        str: Human-readable analysis summary
    """

    # Start with company identification
    summary = f"{company_name} ({ticker}) "

    # Add P/E analysis
    if pe_ratio is not None:
        if pe_ratio < 15:
            summary += f"trades at an attractive P/E of {pe_ratio:.1f}, suggesting potential value. "
        elif pe_ratio < 25:
            summary += f"has a moderate P/E of {pe_ratio:.1f}, in line with market averages. "
        else:
            summary += f"has an elevated P/E of {pe_ratio:.1f}, pricing in strong growth expectations. "
    else:
        summary += "has no available P/E ratio (possibly unprofitable). "

    # Add volatility context
    if beta:
        if beta < 0.8:
            summary += "The stock is less volatile than the market (defensive). "
        elif beta < 1.2:
            summary += "The stock moves roughly in line with the market. "
        else:
            summary += "The stock is more volatile than the market average. "

    # Add 52-week position
    if current_price and week_52_high:
        pct_below = ((week_52_high - current_price) / week_52_high) * 100
        if pct_below < 5:
            summary += "Currently trading near its 52-week high."
        elif pct_below < 20:
            summary += f"Currently {pct_below:.0f}% below its 52-week high."
        else:
            summary += f"Currently {pct_below:.0f}% below its 52-week high — potential opportunity."

    return summary
