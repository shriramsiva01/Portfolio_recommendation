# ============================================================
# ml/trend_analyzer.py — Stock Trend Analysis & Forecasting
# ============================================================
# This module provides stock-level analysis beyond basic ML
# predictions. It computes:
#
#   1. Momentum Score     — Is the stock trending up or down?
#   2. Volatility Profile — How risky is this stock?
#   3. Support/Resistance — Key price levels to watch
#   4. Performance Forecast — Projected return range
#   5. Trend Summary      — Human-readable analysis
#
# DESIGNED FOR FRESHERS: Uses widely-known indicators,
# simple arithmetic, and clear variable names throughout.
# No calculus, matrix math, or advanced quant needed.
# ============================================================

import numpy as np                                # Numerical operations
import pandas as pd                               # DataFrame operations
import yfinance as yf                             # Stock data from Yahoo Finance
from typing import Dict, List, Optional, Tuple    # Type hints
from datetime import datetime, timedelta          # Date math


def analyze_stock_trend(ticker: str, period: str = "6mo") -> Dict:
    """
    Perform comprehensive trend analysis on a single stock.

    This is the MAIN function — fetches data, runs all analyses,
    and returns a structured result dictionary.

    Args:
        ticker: Stock symbol (e.g., "AAPL", "MSFT")
        period: How much historical data to fetch.
                Options: "1mo", "3mo", "6mo", "1y", "2y"
                Default: "6mo" (6 months — good balance of data)

    Returns:
        Dict: Complete analysis with scores, forecasts, and explanations.
              Keys: ticker, momentum_score, volatility_profile,
                    support_resistance, performance_forecast,
                    trend_signals, overall_trend, explanation
    """

    # Step 1: Fetch historical data from Yahoo Finance
    stock = yf.Ticker(ticker)
    history = stock.history(period=period)

    # Check if we got enough data (need at least 30 days for indicators)
    if history.empty or len(history) < 30:
        return _insufficient_data_response(ticker)

    # Step 2: Run each analysis module
    momentum = _calculate_momentum_score(history)
    vol_profile = _calculate_volatility_profile(history)
    support_resistance = _find_support_resistance(history)
    forecast = _forecast_performance(history)
    signals = _identify_trend_signals(history)

    # Step 3: Determine overall trend from momentum score
    if momentum["score"] > 60:
        overall_trend = "bullish"       # Stock is trending up
    elif momentum["score"] < 40:
        overall_trend = "bearish"       # Stock is trending down
    else:
        overall_trend = "neutral"       # No clear direction

    # Step 4: Generate a human-readable explanation
    explanation = _generate_trend_explanation(
        ticker, overall_trend, momentum, vol_profile, forecast
    )

    return {
        "ticker": ticker.upper(),
        "analysis_date": datetime.utcnow().isoformat(),
        "overall_trend": overall_trend,
        "momentum_score": momentum,
        "volatility_profile": vol_profile,
        "support_resistance": support_resistance,
        "performance_forecast": forecast,
        "trend_signals": signals,
        "explanation": explanation,
    }


# ============================================================
# 1. MOMENTUM SCORE (0-100)
# ============================================================

def _calculate_momentum_score(history: pd.DataFrame) -> Dict:
    """
    Calculate a momentum score (0-100) for the stock.

    Momentum = tendency of prices to continue in the same direction.
    We combine three simple signals:
      - Price vs 20-day SMA (is price above or below average?)
      - Price vs 50-day SMA (longer-term trend)
      - Recent returns (last 5 days vs last 20 days)

    Score 0-100:
      0-30 = strong bearish momentum
      30-50 = slight bearish
      50 = neutral
      50-70 = slight bullish
      70-100 = strong bullish momentum

    Args:
        history: DataFrame with OHLCV columns

    Returns:
        Dict: {"score": 65.0, "signal": "bullish", "details": {...}}
    """

    close = history["Close"]

    # Signal 1: Price vs 20-day SMA
    # If current price > 20-day average → bullish (add points)
    # If current price < 20-day average → bearish (subtract points)
    sma_20 = close.rolling(window=20).mean()
    price_vs_sma20 = (close.iloc[-1] / sma_20.iloc[-1] - 1) * 100  # % above/below

    # Signal 2: Price vs 50-day SMA (if we have enough data)
    if len(close) >= 50:
        sma_50 = close.rolling(window=50).mean()
        price_vs_sma50 = (close.iloc[-1] / sma_50.iloc[-1] - 1) * 100
    else:
        price_vs_sma50 = price_vs_sma20  # Fallback to SMA_20

    # Signal 3: Short-term vs medium-term returns
    # Compare last 5 days average return to last 20 days average return
    daily_returns = close.pct_change()
    recent_5d_return = daily_returns.tail(5).mean() * 100   # Average daily % return (5 days)
    recent_20d_return = daily_returns.tail(20).mean() * 100  # Average daily % return (20 days)
    return_acceleration = recent_5d_return - recent_20d_return  # Positive = accelerating

    # Combine signals into a single score (0-100)
    # Start at 50 (neutral), then add/subtract based on signals
    score = 50.0

    # Signal 1: Price vs SMA_20 (weight: 35%)
    # +5% above SMA → +17.5 points; -5% below → -17.5 points
    score += np.clip(price_vs_sma20 * 3.5, -17.5, 17.5)

    # Signal 2: Price vs SMA_50 (weight: 35%)
    score += np.clip(price_vs_sma50 * 3.5, -17.5, 17.5)

    # Signal 3: Return acceleration (weight: 30%)
    score += np.clip(return_acceleration * 30, -15.0, 15.0)

    # Clamp final score to 0-100
    score = float(np.clip(score, 0, 100))

    # Determine signal label
    if score > 60:
        signal = "bullish"
    elif score < 40:
        signal = "bearish"
    else:
        signal = "neutral"

    return {
        "score": round(score, 1),
        "signal": signal,
        "details": {
            "price_vs_sma20_pct": round(float(price_vs_sma20), 2),
            "price_vs_sma50_pct": round(float(price_vs_sma50), 2),
            "return_acceleration": round(float(return_acceleration), 4),
        },
    }


# ============================================================
# 2. VOLATILITY PROFILE
# ============================================================

def _calculate_volatility_profile(history: pd.DataFrame) -> Dict:
    """
    Calculate the stock's volatility profile.

    Volatility = how much the price moves day-to-day.
    High volatility = large daily swings = riskier.
    Low volatility = small daily moves = more predictable.

    We calculate:
      - Daily volatility (std dev of daily returns)
      - Annualized volatility (daily * sqrt(252) — 252 trading days/year)
      - Volatility classification (low/medium/high)
      - Max daily drop in the period

    Args:
        history: DataFrame with OHLCV columns

    Returns:
        Dict: {"daily_volatility": 0.015, "annualized_volatility": 23.8,
               "classification": "medium", "max_daily_drop": -4.2}
    """

    # Calculate daily percentage returns
    daily_returns = history["Close"].pct_change().dropna()

    # Daily volatility = standard deviation of daily returns
    daily_vol = float(daily_returns.std())

    # Annualize it: multiply by sqrt(252)
    # Why sqrt(252)? Because volatility scales with sqrt of time,
    # and there are ~252 trading days in a year
    annualized_vol = round(daily_vol * np.sqrt(252) * 100, 2)  # Convert to percentage

    # Find the worst single-day drop
    max_drop = round(float(daily_returns.min()) * 100, 2)

    # Find the best single-day gain
    max_gain = round(float(daily_returns.max()) * 100, 2)

    # Classify volatility
    if annualized_vol < 15:
        classification = "low"        # Stable stock (think: utilities, consumer staples)
    elif annualized_vol < 30:
        classification = "medium"     # Average stock (think: AAPL, MSFT)
    else:
        classification = "high"       # Volatile stock (think: TSLA, meme stocks)

    return {
        "daily_volatility": round(daily_vol * 100, 4),  # As percentage
        "annualized_volatility": annualized_vol,
        "classification": classification,
        "max_daily_drop_pct": max_drop,
        "max_daily_gain_pct": max_gain,
    }


# ============================================================
# 3. SUPPORT & RESISTANCE LEVELS
# ============================================================

def _find_support_resistance(history: pd.DataFrame) -> Dict:
    """
    Find approximate support and resistance price levels.

    SUPPORT = a price level where the stock tends to stop falling.
              Think of it as a "floor" that catches the price.
    RESISTANCE = a price level where the stock tends to stop rising.
                 Think of it as a "ceiling" that blocks the price.

    We use a simple approach:
      - Support ≈ recent low / 20-day low / 52-week low
      - Resistance ≈ recent high / 20-day high / 52-week high

    This is beginner-friendly — professional traders use more
    advanced methods (Fibonacci, pivot points, order flow).

    Args:
        history: DataFrame with OHLCV columns (must have High, Low, Close)

    Returns:
        Dict: {"support": [180.0, 175.0], "resistance": [200.0, 210.0],
               "current_price": 195.0, "position": "near_resistance"}
    """

    close = history["Close"]
    high = history["High"]
    low = history["Low"]

    current_price = float(close.iloc[-1])

    # Calculate support levels (price floors)
    # Level 1: 20-day low — recent floor
    support_1 = round(float(low.tail(20).min()), 2)
    # Level 2: Full-period low — strongest floor
    support_2 = round(float(low.min()), 2)

    # Calculate resistance levels (price ceilings)
    # Level 1: 20-day high — recent ceiling
    resistance_1 = round(float(high.tail(20).max()), 2)
    # Level 2: Full-period high — strongest ceiling
    resistance_2 = round(float(high.max()), 2)

    # Determine where current price sits relative to support/resistance
    full_range = resistance_2 - support_2
    if full_range > 0:
        position_pct = (current_price - support_2) / full_range * 100
        if position_pct > 80:
            position = "near_resistance"   # Price is high — might face selling pressure
        elif position_pct < 20:
            position = "near_support"      # Price is low — might find buyers
        else:
            position = "mid_range"         # Price is in the middle — no strong signal
    else:
        position = "mid_range"

    return {
        "support": [support_1, support_2],
        "resistance": [resistance_1, resistance_2],
        "current_price": round(current_price, 2),
        "position": position,
    }


# ============================================================
# 4. PERFORMANCE FORECAST
# ============================================================

def _forecast_performance(history: pd.DataFrame) -> Dict:
    """
    Generate a simple performance forecast for the next 30 days.

    Uses the historical average return and volatility to project
    a range of possible future prices.

    METHOD: Monte Carlo–inspired approach (simplified):
      - Average daily return → projects the "expected" price
      - Daily volatility → creates an "optimistic" and "pessimistic" range
      - Uses ±1 standard deviation as the range (covers ~68% of outcomes)

    This is a SIMPLIFIED forecast — real quant models use much more
    sophisticated methods. But this is realistic for a fresher project.

    Args:
        history: DataFrame with OHLCV columns

    Returns:
        Dict: {"horizon_days": 30, "current_price": 195.0,
               "projected_price": 200.0, "optimistic_price": 215.0,
               "pessimistic_price": 185.0, "expected_return_pct": 2.5}
    """

    close = history["Close"]
    daily_returns = close.pct_change().dropna()

    current_price = float(close.iloc[-1])

    # Calculate average daily return and volatility
    avg_daily_return = float(daily_returns.mean())
    daily_volatility = float(daily_returns.std())

    # Forecast horizon: 30 trading days (~1.5 months)
    horizon = 30

    # Expected price = current price * (1 + avg_daily_return)^horizon
    # This assumes returns compound daily
    expected_price = current_price * (1 + avg_daily_return) ** horizon

    # Optimistic case: add 1 standard deviation (upper range)
    # sqrt(horizon) scales the volatility over the forecast period
    optimistic_price = current_price * (1 + avg_daily_return + daily_volatility * np.sqrt(horizon) / np.sqrt(horizon)) ** horizon
    # Simpler: just add volatility-based range to expected
    vol_range = current_price * daily_volatility * np.sqrt(horizon)
    optimistic_price = expected_price + vol_range
    pessimistic_price = expected_price - vol_range

    # Calculate expected percentage return
    expected_return_pct = ((expected_price / current_price) - 1) * 100

    # Calculate annualized return (for comparison)
    annualized_return = ((1 + avg_daily_return) ** 252 - 1) * 100

    return {
        "horizon_days": horizon,
        "current_price": round(current_price, 2),
        "projected_price": round(expected_price, 2),
        "optimistic_price": round(optimistic_price, 2),
        "pessimistic_price": round(max(0, pessimistic_price), 2),  # Price can't be negative
        "expected_return_pct": round(expected_return_pct, 2),
        "annualized_return_pct": round(annualized_return, 2),
    }


# ============================================================
# 5. TREND SIGNALS
# ============================================================

def _identify_trend_signals(history: pd.DataFrame) -> List[Dict]:
    """
    Identify active trend signals (like a technical analysis checklist).

    Each signal tells the user one thing about the stock's direction.
    We check 5 simple indicators and report which are bullish,
    bearish, or neutral.

    Signals checked:
      1. SMA Crossover — Is short-term MA above or below long-term MA?
      2. RSI Level     — Is the stock overbought or oversold?
      3. Volume Trend  — Is trading activity increasing or decreasing?
      4. Price Momentum — Is the stock accelerating or decelerating?
      5. Trend Strength — How strong is the current trend?

    Args:
        history: DataFrame with OHLCV columns

    Returns:
        List[Dict]: Each dict has {"name": ..., "signal": ..., "description": ...}
    """

    close = history["Close"]
    volume = history["Volume"]
    signals = []

    # ---- Signal 1: SMA Crossover ----
    sma_5 = close.rolling(window=5).mean().iloc[-1]
    sma_20 = close.rolling(window=20).mean().iloc[-1]

    if sma_5 > sma_20 * 1.01:
        signals.append({
            "name": "SMA Crossover",
            "signal": "bullish",
            "description": "5-day MA is above 20-day MA — short-term uptrend",
        })
    elif sma_5 < sma_20 * 0.99:
        signals.append({
            "name": "SMA Crossover",
            "signal": "bearish",
            "description": "5-day MA is below 20-day MA — short-term downtrend",
        })
    else:
        signals.append({
            "name": "SMA Crossover",
            "signal": "neutral",
            "description": "Moving averages are converging — no clear direction",
        })

    # ---- Signal 2: RSI Level ----
    delta = close.diff()
    gain = delta.where(delta > 0, 0)
    loss = (-delta).where(delta < 0, 0)
    avg_gain = gain.rolling(window=14).mean().iloc[-1]
    avg_loss = loss.rolling(window=14).mean().iloc[-1]
    rsi = 100 - (100 / (1 + avg_gain / avg_loss)) if avg_loss > 0 else 50

    if rsi > 70:
        signals.append({
            "name": "RSI (14-day)",
            "signal": "bearish",
            "description": f"RSI = {rsi:.0f} — overbought territory, may see a pullback",
        })
    elif rsi < 30:
        signals.append({
            "name": "RSI (14-day)",
            "signal": "bullish",
            "description": f"RSI = {rsi:.0f} — oversold territory, may see a bounce",
        })
    else:
        signals.append({
            "name": "RSI (14-day)",
            "signal": "neutral",
            "description": f"RSI = {rsi:.0f} — within normal range",
        })

    # ---- Signal 3: Volume Trend ----
    avg_vol_5 = volume.tail(5).mean()
    avg_vol_20 = volume.tail(20).mean()
    vol_change = ((avg_vol_5 / avg_vol_20) - 1) * 100 if avg_vol_20 > 0 else 0

    if vol_change > 20:
        signals.append({
            "name": "Volume Trend",
            "signal": "bullish",
            "description": f"Volume up {vol_change:.0f}% vs average — increasing interest",
        })
    elif vol_change < -20:
        signals.append({
            "name": "Volume Trend",
            "signal": "bearish",
            "description": f"Volume down {abs(vol_change):.0f}% vs average — declining interest",
        })
    else:
        signals.append({
            "name": "Volume Trend",
            "signal": "neutral",
            "description": "Volume near average — normal trading activity",
        })

    # ---- Signal 4: Price Momentum (10-day return) ----
    ten_day_return = ((close.iloc[-1] / close.iloc[-10]) - 1) * 100 if len(close) >= 10 else 0

    if ten_day_return > 3:
        signals.append({
            "name": "Price Momentum",
            "signal": "bullish",
            "description": f"Up {ten_day_return:.1f}% in last 10 days — positive momentum",
        })
    elif ten_day_return < -3:
        signals.append({
            "name": "Price Momentum",
            "signal": "bearish",
            "description": f"Down {abs(ten_day_return):.1f}% in last 10 days — negative momentum",
        })
    else:
        signals.append({
            "name": "Price Momentum",
            "signal": "neutral",
            "description": f"Price changed {ten_day_return:.1f}% in 10 days — sideways movement",
        })

    # ---- Signal 5: Trend Strength (price above/below key MAs) ----
    current = close.iloc[-1]
    above_sma5 = current > sma_5
    above_sma20 = current > sma_20

    if above_sma5 and above_sma20:
        signals.append({
            "name": "Trend Strength",
            "signal": "bullish",
            "description": "Price above both 5-day and 20-day averages — strong uptrend",
        })
    elif not above_sma5 and not above_sma20:
        signals.append({
            "name": "Trend Strength",
            "signal": "bearish",
            "description": "Price below both 5-day and 20-day averages — strong downtrend",
        })
    else:
        signals.append({
            "name": "Trend Strength",
            "signal": "neutral",
            "description": "Mixed position relative to moving averages — trend uncertain",
        })

    return signals


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def _insufficient_data_response(ticker: str) -> Dict:
    """Return a default response when insufficient data is available."""
    return {
        "ticker": ticker.upper(),
        "analysis_date": datetime.utcnow().isoformat(),
        "overall_trend": "unknown",
        "momentum_score": {"score": 50.0, "signal": "neutral", "details": {}},
        "volatility_profile": {
            "daily_volatility": 0, "annualized_volatility": 0,
            "classification": "unknown", "max_daily_drop_pct": 0, "max_daily_gain_pct": 0,
        },
        "support_resistance": {
            "support": [], "resistance": [],
            "current_price": 0, "position": "unknown",
        },
        "performance_forecast": {
            "horizon_days": 30, "current_price": 0,
            "projected_price": 0, "optimistic_price": 0, "pessimistic_price": 0,
            "expected_return_pct": 0, "annualized_return_pct": 0,
        },
        "trend_signals": [],
        "explanation": f"Insufficient historical data for {ticker}. Need at least 30 days.",
    }


def _generate_trend_explanation(
    ticker: str,
    overall_trend: str,
    momentum: Dict,
    vol_profile: Dict,
    forecast: Dict,
) -> str:
    """
    Generate a human-readable summary of the trend analysis.

    Writes 2-3 sentences that a beginner investor can understand,
    covering the trend direction, volatility, and forecast.

    Args:
        ticker: Stock symbol
        overall_trend: "bullish", "bearish", or "neutral"
        momentum: Momentum score dict
        vol_profile: Volatility profile dict
        forecast: Performance forecast dict

    Returns:
        str: Multi-sentence analysis explanation
    """

    # Trend description
    trend_text = {
        "bullish": f"{ticker} shows bullish momentum with a score of {momentum['score']}/100. "
                   "The stock is trending upward based on moving average analysis. ",
        "bearish": f"{ticker} shows bearish momentum with a score of {momentum['score']}/100. "
                   "The stock is under selling pressure based on recent indicators. ",
        "neutral": f"{ticker} shows neutral momentum with a score of {momentum['score']}/100. "
                   "The stock is moving sideways without a clear directional trend. ",
    }

    text = trend_text.get(overall_trend, f"{ticker} trend analysis complete. ")

    # Volatility context
    vol_class = vol_profile["classification"]
    ann_vol = vol_profile["annualized_volatility"]
    text += f"Volatility is {vol_class} at {ann_vol}% annualized. "

    # Forecast
    exp_ret = forecast["expected_return_pct"]
    if exp_ret > 0:
        text += f"The 30-day projected return is +{exp_ret:.1f}% "
    else:
        text += f"The 30-day projected return is {exp_ret:.1f}% "

    text += (
        f"(range: {forecast['pessimistic_price']:.0f} to "
        f"{forecast['optimistic_price']:.0f})."
    )

    return text
