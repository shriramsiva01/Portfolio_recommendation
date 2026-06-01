# ============================================================
# backend/services/ml_predictor.py — ML Prediction Service
# ============================================================
# This module loads a trained ML model and uses it to predict
# stock price trends (up/down/neutral).
#
# FLOW:
#   1. Load the serialized model from ml/saved_models/
#   2. Fetch latest stock data from yfinance
#   3. Compute technical features (SMA, RSI, MACD, etc.)
#   4. Feed features into the model
#   5. Return prediction with confidence score
#   6. Save prediction to the database
#
# If no trained model exists, we fall back to a simple
# heuristic-based prediction.
# ============================================================

import os                                                     # For file path operations
import joblib                                                 # For loading serialized ML models
import numpy as np                                            # Numerical operations
import pandas as pd                                           # DataFrame operations
import yfinance as yf                                         # Stock data fetching
from datetime import datetime, date                           # Date handling
from sqlalchemy.orm import Session                            # Database session
from backend.models.stock import Prediction                   # Prediction ORM model
from typing import Dict, Optional                             # Type hints

# ---- Path to saved models directory ----
# os.path.dirname(__file__) gets the directory of THIS file (backend/services/)
# We go up two levels (../../) to reach the project root, then into ml/saved_models/
MODEL_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),  # Go to project root
    "ml", "saved_models"                                          # Then into ml/saved_models/
)

# ---- Global model variable ----
# We load the model ONCE at startup and reuse it for all predictions.
# This avoids re-loading from disk on every API call.
_model = None  # Will hold the loaded scikit-learn model


def load_model() -> bool:
    """
    Load the trained ML model from disk into memory.

    Called once at application startup. If the model file doesn't exist
    (hasn't been trained yet), we log a warning and fall back to heuristics.

    Returns:
        bool: True if model loaded successfully, False otherwise
    """

    global _model  # Modify the module-level variable

    # Construct the full path to the model file
    model_path = os.path.join(MODEL_DIR, "trend_model.joblib")

    # Check if the model file exists
    if os.path.exists(model_path):
        # joblib.load() deserializes the model from the .joblib file
        # This restores the exact same scikit-learn model that was saved during training
        _model = joblib.load(model_path)
        print(f"✅ ML model loaded from {model_path}")
        return True
    else:
        print(f"⚠️  No trained model found at {model_path}")
        print("   Run 'python -m ml.train_model' to train the model.")
        print("   Using heuristic fallback for predictions.")
        _model = None
        return False


def predict_trend(ticker: str, db: Optional[Session] = None) -> Dict:
    """
    Predict the stock price trend for a given ticker.

    If a trained ML model is available, uses it for prediction.
    Otherwise, falls back to a heuristic based on recent price movement.

    Args:
        ticker: Stock symbol (e.g., "AAPL")
        db: Optional database session for saving the prediction

    Returns:
        Dict: {
            "ticker": "AAPL",
            "prediction_date": "2024-01-15",
            "trend": "up",
            "confidence": 0.72,
            "model_version": "v1.0"
        }
    """

    # Step 1: Fetch recent historical data for feature computation
    stock = yf.Ticker(ticker)
    history = stock.history(period="3mo")  # 3 months of daily data

    if history.empty or len(history) < 30:
        # Not enough data to make a prediction
        return {
            "ticker": ticker.upper(),
            "prediction_date": date.today().isoformat(),
            "trend": "neutral",
            "confidence": 0.0,
            "model_version": "insufficient_data",
        }

    # Step 2: Compute features from the raw data
    features = _compute_features(history)

    if features is None:
        # Feature computation failed
        return {
            "ticker": ticker.upper(),
            "prediction_date": date.today().isoformat(),
            "trend": "neutral",
            "confidence": 0.0,
            "model_version": "feature_error",
        }

    # Step 3: Make prediction
    if _model is not None:
        # ---- ML Model Prediction ----
        prediction_result = _predict_with_model(features)
    else:
        # ---- Heuristic Fallback ----
        prediction_result = _predict_heuristic(history)

    # Step 4: Build the response
    result = {
        "ticker": ticker.upper(),
        "prediction_date": date.today().isoformat(),
        "trend": prediction_result["trend"],
        "confidence": prediction_result["confidence"],
        "model_version": prediction_result.get("model_version", "v1.0"),
    }

    # Step 5: Save prediction to database (if session provided)
    if db:
        _save_prediction(result, db)

    return result


def _compute_features(history: pd.DataFrame) -> Optional[np.ndarray]:
    """
    Compute technical indicator features from raw OHLCV data.

    These are the same features used during model training.
    The model expects features in the EXACT SAME order.

    Features computed:
      1. SMA_5     — 5-day Simple Moving Average ratio to price
      2. SMA_20    — 20-day Simple Moving Average ratio to price
      3. RSI_14    — 14-day Relative Strength Index
      4. MACD      — Moving Average Convergence Divergence
      5. Volatility — 20-day rolling standard deviation of returns
      6. Volume_Ratio — Current volume vs 20-day average volume
      7. Daily_Return — Latest daily return percentage

    Args:
        history: pandas DataFrame with OHLCV columns

    Returns:
        Optional[np.ndarray]: Feature array of shape (1, 7), or None if computation fails
    """

    try:
        # Get the closing prices as a pandas Series
        close = history["Close"]
        volume = history["Volume"]

        # ---- Feature 1: SMA_5 ratio ----
        # Simple Moving Average: average of last 5 closing prices
        # We compute the RATIO of current price to SMA (>1 = price above average)
        sma_5 = close.rolling(window=5).mean()
        sma_5_ratio = (close / sma_5).iloc[-1]  # .iloc[-1] gets the last (most recent) value

        # ---- Feature 2: SMA_20 ratio ----
        sma_20 = close.rolling(window=20).mean()
        sma_20_ratio = (close / sma_20).iloc[-1]

        # ---- Feature 3: RSI (Relative Strength Index) ----
        # RSI measures the speed and magnitude of price changes
        # RSI > 70 = overbought (might go down), RSI < 30 = oversold (might go up)
        delta = close.diff()                          # Daily price changes
        gain = delta.where(delta > 0, 0)             # Only positive changes (gains)
        loss = (-delta).where(delta < 0, 0)          # Only negative changes (losses)
        avg_gain = gain.rolling(window=14).mean()     # Average gain over 14 days
        avg_loss = loss.rolling(window=14).mean()     # Average loss over 14 days

        # RSI formula: 100 - (100 / (1 + RS)), where RS = avg_gain / avg_loss
        rs = avg_gain / avg_loss
        rsi = (100 - (100 / (1 + rs))).iloc[-1]

        # ---- Feature 4: MACD ----
        # MACD = 12-day EMA - 26-day EMA
        # Positive MACD = bullish momentum, Negative = bearish
        ema_12 = close.ewm(span=12, adjust=False).mean()  # Exponential Moving Average (12-day)
        ema_26 = close.ewm(span=26, adjust=False).mean()  # Exponential Moving Average (26-day)
        macd = (ema_12 - ema_26).iloc[-1]

        # ---- Feature 5: Volatility ----
        # 20-day rolling standard deviation of daily returns
        daily_returns = close.pct_change()                    # Percentage change day-over-day
        volatility = daily_returns.rolling(window=20).std().iloc[-1]

        # ---- Feature 6: Volume Ratio ----
        # Current volume compared to 20-day average
        # >1 means higher than usual trading activity
        avg_volume = volume.rolling(window=20).mean()
        volume_ratio = (volume / avg_volume).iloc[-1]

        # ---- Feature 7: Latest Daily Return ----
        daily_return = daily_returns.iloc[-1]

        # Combine all features into a single array
        # Shape: (1, 7) — 1 sample with 7 features
        features = np.array([[
            sma_5_ratio,
            sma_20_ratio,
            rsi,
            macd,
            volatility,
            volume_ratio,
            daily_return,
        ]])

        # Replace any NaN or infinite values with 0
        features = np.nan_to_num(features, nan=0.0, posinf=0.0, neginf=0.0)

        return features

    except Exception as e:
        print(f"Error computing features: {e}")
        return None


def _predict_with_model(features: np.ndarray) -> Dict:
    """
    Make a prediction using the trained ML model.

    Uses the scikit-learn model's predict() for the trend direction
    and predict_proba() for the confidence score.

    Args:
        features: Feature array of shape (1, 7)

    Returns:
        Dict: {"trend": "up", "confidence": 0.72, "model_version": "v1.0"}
    """

    # predict() returns the class label: 0=down, 1=neutral, 2=up
    prediction_encoded = _model.predict(features)[0]

    # predict_proba() returns probability for each class
    # Shape: [[0.15, 0.13, 0.72]] — probabilities for [down, neutral, up]
    probabilities = _model.predict_proba(features)[0]

    # Map encoded prediction back to human-readable label
    trend_map = {0: "down", 1: "neutral", 2: "up"}
    trend = trend_map.get(prediction_encoded, "neutral")

    # Confidence is the probability of the predicted class
    confidence = round(float(max(probabilities)), 4)

    return {
        "trend": trend,
        "confidence": confidence,
        "model_version": "v1.0",
    }


def _predict_heuristic(history: pd.DataFrame) -> Dict:
    """
    Fallback prediction using simple price momentum heuristic.

    Used when no trained ML model is available. Analyzes recent
    price trends to make a basic prediction.

    Algorithm:
      - Calculate 5-day and 20-day moving averages
      - If 5-day MA > 20-day MA → "up" (short-term momentum is bullish)
      - If 5-day MA < 20-day MA → "down" (short-term momentum is bearish)
      - Otherwise → "neutral"
      - Confidence based on the gap between the two MAs

    Args:
        history: pandas DataFrame with OHLCV columns

    Returns:
        Dict: {"trend": "up", "confidence": 0.55, "model_version": "heuristic"}
    """

    close = history["Close"]

    # Calculate moving averages
    sma_5 = close.rolling(window=5).mean().iloc[-1]
    sma_20 = close.rolling(window=20).mean().iloc[-1]

    # Determine trend based on MA crossover
    if sma_5 > sma_20 * 1.01:       # 5-day MA is more than 1% above 20-day MA
        trend = "up"
        confidence = min(0.7, 0.5 + abs(sma_5 - sma_20) / sma_20)
    elif sma_5 < sma_20 * 0.99:     # 5-day MA is more than 1% below 20-day MA
        trend = "down"
        confidence = min(0.7, 0.5 + abs(sma_5 - sma_20) / sma_20)
    else:                             # MAs are close together — no clear trend
        trend = "neutral"
        confidence = 0.4

    return {
        "trend": trend,
        "confidence": round(confidence, 4),
        "model_version": "heuristic",
    }


def _save_prediction(result: Dict, db: Session) -> None:
    """
    Save a prediction to the database for historical tracking.

    Args:
        result: Prediction result dictionary
        db: SQLAlchemy database session
    """

    prediction = Prediction(
        ticker=result["ticker"],
        prediction_date=datetime.strptime(result["prediction_date"], "%Y-%m-%d").date(),
        trend=result["trend"],
        confidence=result["confidence"],
        model_version=result["model_version"],
    )

    db.add(prediction)   # Stage for insertion
    db.commit()          # Save to database
