# ============================================================
# ml/feature_engineering.py — Feature Engineering for ML Model
# ============================================================
# This module computes technical indicators from raw OHLCV stock
# data to create features for the ML model.
#
# TECHNICAL INDICATORS EXPLAINED:
# These are mathematical calculations traders use to predict
# future price movements based on historical patterns.
#
# We compute 7 features:
#   1. SMA_5_ratio  — Short-term trend (5-day moving average)
#   2. SMA_20_ratio — Medium-term trend (20-day moving average)
#   3. RSI_14       — Overbought/oversold indicator
#   4. MACD         — Momentum indicator
#   5. Volatility   — Price fluctuation measure
#   6. Volume_ratio — Trading activity indicator
#   7. Daily_return  — Most recent price change
# ============================================================

import pandas as pd   # DataFrame operations for tabular data
import numpy as np    # Numerical operations


def compute_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute all technical indicator features from raw OHLCV data.

    Takes a DataFrame with columns: Open, High, Low, Close, Volume
    and returns the same DataFrame with additional feature columns added.

    Args:
        df: pandas DataFrame with OHLCV columns. Index should be DatetimeIndex.
            Expected columns: 'Open', 'High', 'Low', 'Close', 'Volume'

    Returns:
        pd.DataFrame: Original DataFrame with added feature columns.
                      Rows with NaN values (from rolling calculations) are dropped.
    """

    # Make a copy so we don't modify the original DataFrame
    # This is a best practice — avoids unexpected side effects
    data = df.copy()

    # ---- Feature 1: SMA_5_ratio (5-Day Simple Moving Average Ratio) ----
    # Simple Moving Average = average of the last N closing prices
    # We compute the RATIO of current price to SMA:
    #   > 1.0 means price is ABOVE the average (bullish signal)
    #   < 1.0 means price is BELOW the average (bearish signal)
    #
    # .rolling(window=5) creates a sliding window of 5 days
    # .mean() computes the average within that window
    sma_5 = data["Close"].rolling(window=5).mean()
    data["SMA_5_ratio"] = data["Close"] / sma_5

    # ---- Feature 2: SMA_20_ratio (20-Day Simple Moving Average Ratio) ----
    # Same as above but with a 20-day window — captures medium-term trend
    # When SMA_5 > SMA_20, it's a "golden cross" (bullish)
    # When SMA_5 < SMA_20, it's a "death cross" (bearish)
    sma_20 = data["Close"].rolling(window=20).mean()
    data["SMA_20_ratio"] = data["Close"] / sma_20

    # ---- Feature 3: RSI_14 (14-Day Relative Strength Index) ----
    # RSI measures the speed and change of price movements
    # Range: 0 to 100
    #   RSI > 70 → "overbought" — price may have risen too fast, could drop
    #   RSI < 30 → "oversold" — price may have fallen too fast, could bounce
    #   RSI ~ 50 → neutral
    #
    # Formula:
    #   Step 1: Calculate daily price changes (deltas)
    #   Step 2: Separate gains (positive changes) and losses (negative changes)
    #   Step 3: Average the gains and losses over 14 days
    #   Step 4: RS = Average Gain / Average Loss
    #   Step 5: RSI = 100 - (100 / (1 + RS))
    delta = data["Close"].diff()                           # Price change each day (Close - previous Close)
    gain = delta.where(delta > 0, 0)                      # Keep only positive changes (gains), replace negatives with 0
    loss = (-delta).where(delta < 0, 0)                   # Keep only negative changes (losses) as positive numbers
    avg_gain = gain.rolling(window=14).mean()              # Average gain over 14 days
    avg_loss = loss.rolling(window=14).mean()              # Average loss over 14 days
    rs = avg_gain / avg_loss                               # Relative Strength
    data["RSI_14"] = 100 - (100 / (1 + rs))               # Convert RS to RSI (0-100 scale)

    # ---- Feature 4: MACD (Moving Average Convergence Divergence) ----
    # MACD measures momentum by comparing two exponential moving averages
    # MACD = 12-day EMA - 26-day EMA
    #   Positive MACD → bullish momentum (short-term MA above long-term MA)
    #   Negative MACD → bearish momentum (short-term MA below long-term MA)
    #
    # EMA (Exponential Moving Average) gives more weight to recent prices
    # compared to SMA which weights all prices equally
    ema_12 = data["Close"].ewm(span=12, adjust=False).mean()  # 12-day EMA
    ema_26 = data["Close"].ewm(span=26, adjust=False).mean()  # 26-day EMA
    data["MACD"] = ema_12 - ema_26                             # MACD line

    # ---- Feature 5: Volatility (20-Day Rolling Standard Deviation) ----
    # Volatility measures how much the price fluctuates
    # Higher volatility = more unpredictable price movements
    # We compute the standard deviation of daily RETURNS (not prices)
    # over a 20-day window
    daily_returns = data["Close"].pct_change()                  # Percentage change day-over-day
    data["Volatility"] = daily_returns.rolling(window=20).std() # Standard deviation of returns

    # ---- Feature 6: Volume_ratio (Current Volume vs 20-Day Average) ----
    # Compares today's trading volume to the 20-day average
    #   > 1.0 → higher than usual activity (could signal a big move)
    #   < 1.0 → lower than usual activity (quiet market)
    # Volume spikes often precede or accompany significant price moves
    avg_volume = data["Volume"].rolling(window=20).mean()       # 20-day average volume
    data["Volume_ratio"] = data["Volume"] / avg_volume          # Ratio to average

    # ---- Feature 7: Daily_return (Latest Daily Return) ----
    # Simply the percentage price change from the previous day
    # Positive = price went up, Negative = price went down
    data["Daily_return"] = daily_returns                         # Already computed above

    # ---- Drop rows with NaN values ----
    # The rolling calculations produce NaN for the first N rows
    # (e.g., SMA_20 needs 20 days of data, so the first 19 rows are NaN)
    # We drop these rows because the model can't handle NaN values
    data = data.dropna()

    return data


def create_labels(df: pd.DataFrame, threshold: float = 0.01) -> pd.DataFrame:
    """
    Create prediction labels (up/down/neutral) based on next-day price change.

    The model learns to predict what will happen TOMORROW based on TODAY's features.
    We compare tomorrow's closing price to today's:
      - If tomorrow's close is >1% higher → label = 2 ("up")
      - If tomorrow's close is >1% lower  → label = 0 ("down")
      - Otherwise                          → label = 1 ("neutral")

    Args:
        df: DataFrame with 'Close' column and feature columns
        threshold: Minimum change to be classified as up/down (default: 1%)

    Returns:
        pd.DataFrame: DataFrame with added 'Target' column (0=down, 1=neutral, 2=up)
                      Last row is dropped (no "next day" to compare against)
    """

    # Make a copy to avoid modifying the original
    data = df.copy()

    # Calculate the percentage change from today to tomorrow
    # .shift(-1) shifts the Close column UP by 1 row
    # So for each row, we're comparing tomorrow's Close to today's Close
    next_day_return = data["Close"].shift(-1) / data["Close"] - 1

    # Apply classification rules using np.where (vectorized if-else)
    # np.where(condition, value_if_true, value_if_false)
    data["Target"] = np.where(
        next_day_return > threshold,    # If next-day return > +1%
        2,                              # → Label "up" (encoded as 2)
        np.where(
            next_day_return < -threshold,  # Else if next-day return < -1%
            0,                             # → Label "down" (encoded as 0)
            1,                             # → Otherwise "neutral" (encoded as 1)
        ),
    )

    # Drop the last row — it has NaN because there's no "next day" data
    data = data.dropna(subset=["Target"])

    # Convert Target to integer type (np.where returns float by default)
    data["Target"] = data["Target"].astype(int)

    return data


# ---- List of feature column names ----
# This defines the exact features the model expects, in order
# Used during both training and inference to ensure consistency
FEATURE_COLUMNS = [
    "SMA_5_ratio",     # 5-day SMA ratio to price
    "SMA_20_ratio",    # 20-day SMA ratio to price
    "RSI_14",          # 14-day Relative Strength Index
    "MACD",            # Moving Average Convergence Divergence
    "Volatility",      # 20-day rolling volatility
    "Volume_ratio",    # Volume vs 20-day average
    "Daily_return",    # Latest daily return
]
