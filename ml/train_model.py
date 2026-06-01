# ============================================================
# ml/train_model.py — ML Model Training Script
# ============================================================
# This is the TRAINING PIPELINE for the stock trend prediction model.
#
# Run this script to:
#   1. Fetch 2 years of historical data for multiple stocks
#   2. Compute technical indicator features
#   3. Create up/down/neutral labels
#   4. Train a Random Forest Classifier
#   5. Evaluate the model with accuracy, F1-score, confusion matrix
#   6. Save the trained model to ml/saved_models/trend_model.joblib
#
# Usage:
#   python -m ml.train_model
#
# This needs to be run ONCE before starting the backend.
# You can re-run it periodically to retrain with newer data.
# ============================================================

import os                                                  # File path operations
import sys                                                 # System path manipulation
import numpy as np                                         # Numerical operations
import pandas as pd                                        # DataFrame operations
import yfinance as yf                                      # Stock data fetching
import joblib                                              # Model serialization (save/load)
from sklearn.ensemble import RandomForestClassifier        # The ML model we're using
from sklearn.model_selection import train_test_split        # Split data into train/test
from sklearn.metrics import (                              # Model evaluation metrics
    accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.preprocessing import StandardScaler           # Feature normalization

# Import our feature engineering functions
from ml.feature_engineering import compute_features, create_labels, FEATURE_COLUMNS


# ---- Configuration ----
# Stocks to train on — using multiple stocks gives the model more data
# and helps it learn general patterns (not just one stock's quirks)
TRAINING_TICKERS = [
    "AAPL",   # Apple — large-cap tech
    "MSFT",   # Microsoft — large-cap tech
    "GOOGL",  # Alphabet — large-cap tech
    "AMZN",   # Amazon — large-cap e-commerce/cloud
    "TSLA",   # Tesla — high-volatility growth
    "JPM",    # JPMorgan — large-cap finance
    "JNJ",    # Johnson & Johnson — large-cap healthcare
    "SPY",    # S&P 500 ETF — market index
]

# How much historical data to fetch (yfinance period parameter)
TRAINING_PERIOD = "2y"  # 2 years of daily data

# Path to save the trained model
MODEL_SAVE_PATH = os.path.join(
    os.path.dirname(__file__),       # ml/ directory
    "saved_models",                  # saved_models/ subdirectory
    "trend_model.joblib",            # model filename
)

# Path to save the feature scaler
SCALER_SAVE_PATH = os.path.join(
    os.path.dirname(__file__),
    "saved_models",
    "feature_scaler.joblib",
)


def fetch_training_data() -> pd.DataFrame:
    """
    Fetch historical stock data for all training tickers and combine into one DataFrame.

    Downloads 2 years of daily OHLCV data from yfinance for each ticker,
    adds a 'Ticker' column to identify which stock the data belongs to,
    and concatenates everything into a single large DataFrame.

    Returns:
        pd.DataFrame: Combined historical data for all tickers
    """

    print("📊 Fetching historical data from yfinance...")
    print(f"   Tickers: {', '.join(TRAINING_TICKERS)}")
    print(f"   Period: {TRAINING_PERIOD}")

    all_data = []  # Will hold DataFrames for each ticker

    for ticker in TRAINING_TICKERS:
        print(f"   ⏳ Fetching {ticker}...", end=" ")

        try:
            # Create a Ticker object and fetch historical data
            stock = yf.Ticker(ticker)
            history = stock.history(period=TRAINING_PERIOD)

            if history.empty:
                # Skip tickers with no data
                print("❌ No data")
                continue

            # Add a column to identify which stock this data belongs to
            history["Ticker"] = ticker

            all_data.append(history)
            print(f"✅ {len(history)} rows")

        except Exception as e:
            # If one ticker fails, continue with others
            print(f"❌ Error: {e}")
            continue

    # Concatenate all DataFrames into one large DataFrame
    # ignore_index=False preserves the DatetimeIndex
    if not all_data:
        raise ValueError("No data fetched for any ticker!")

    combined = pd.concat(all_data)
    print(f"\n   Total rows: {len(combined)}")

    return combined


def prepare_training_data(raw_data: pd.DataFrame) -> tuple:
    """
    Process raw stock data into features (X) and labels (y) for training.

    For each ticker:
      1. Compute technical features (SMA, RSI, MACD, etc.)
      2. Create labels (up/down/neutral based on next-day change)
      3. Extract feature columns

    Then combine all tickers' data and split into train/test sets.

    Args:
        raw_data: Combined historical data DataFrame with 'Ticker' column

    Returns:
        tuple: (X_train, X_test, y_train, y_test) — ready for model training
    """

    print("\n🔧 Computing features and labels...")

    all_features = []   # Will hold feature DataFrames
    all_labels = []     # Will hold label Series

    # Process each ticker separately (features are computed per-stock)
    for ticker in raw_data["Ticker"].unique():
        # Filter data for this ticker
        ticker_data = raw_data[raw_data["Ticker"] == ticker].copy()

        # Remove the 'Ticker' column (not a feature)
        ticker_data = ticker_data.drop(columns=["Ticker"])

        # Step 1: Compute technical features
        featured_data = compute_features(ticker_data)

        # Step 2: Create labels (up/down/neutral)
        labeled_data = create_labels(featured_data)

        if labeled_data.empty:
            print(f"   ⚠️  {ticker}: No valid data after feature engineering")
            continue

        # Step 3: Extract feature columns and labels
        X = labeled_data[FEATURE_COLUMNS]          # Feature matrix
        y = labeled_data["Target"]                  # Label vector

        all_features.append(X)
        all_labels.append(y)

        print(f"   ✅ {ticker}: {len(X)} samples")

    # Combine all tickers' data
    X_combined = pd.concat(all_features, ignore_index=True)
    y_combined = pd.concat(all_labels, ignore_index=True)

    print(f"\n   Total training samples: {len(X_combined)}")
    print(f"   Feature count: {X_combined.shape[1]}")

    # Print label distribution (how many up/down/neutral)
    label_map = {0: "down", 1: "neutral", 2: "up"}
    print("\n   Label distribution:")
    for label_val, count in y_combined.value_counts().sort_index().items():
        pct = count / len(y_combined) * 100
        print(f"     {label_map.get(label_val, label_val)}: {count} ({pct:.1f}%)")

    # Replace any NaN or infinite values with 0
    X_combined = X_combined.replace([np.inf, -np.inf], 0)
    X_combined = X_combined.fillna(0)

    # Split into training (80%) and testing (20%) sets
    # random_state=42 ensures reproducible splits (same split every time)
    # stratify=y_combined ensures proportional label distribution in both sets
    X_train, X_test, y_train, y_test = train_test_split(
        X_combined,                       # Features
        y_combined,                       # Labels
        test_size=0.2,                    # 20% for testing
        random_state=42,                  # Reproducibility seed
        stratify=y_combined,              # Maintain label proportions in split
    )

    print(f"\n   Training set: {len(X_train)} samples")
    print(f"   Test set: {len(X_test)} samples")

    return X_train, X_test, y_train, y_test


def train_model(X_train, y_train) -> RandomForestClassifier:
    """
    Train a Random Forest Classifier on the prepared training data.

    WHY RANDOM FOREST?
    - Works well with tabular data (our technical indicators)
    - Handles non-linear relationships between features and labels
    - Resistant to overfitting (ensemble of many decision trees)
    - No need for feature scaling (trees split on thresholds)
    - Provides feature importance scores (which indicators matter most)
    - Interpretable for a portfolio project

    Args:
        X_train: Training features DataFrame
        y_train: Training labels Series

    Returns:
        RandomForestClassifier: Trained model
    """

    print("\n🤖 Training Random Forest Classifier...")

    # Create the model with specific hyperparameters
    model = RandomForestClassifier(
        n_estimators=200,           # Number of decision trees in the forest
                                     # More trees = better accuracy but slower training
        max_depth=10,               # Maximum depth of each tree
                                     # Prevents overfitting (too-deep trees memorize data)
        min_samples_split=10,       # Minimum samples needed to split a node
                                     # Higher values = simpler trees = less overfitting
        min_samples_leaf=5,         # Minimum samples in a leaf node
                                     # Ensures each prediction has enough supporting data
        random_state=42,            # Reproducibility — same result every time
        n_jobs=-1,                  # Use ALL CPU cores for parallel training
        class_weight="balanced",    # Adjust weights to handle imbalanced classes
                                     # (if "neutral" is more common than "up"/"down")
    )

    # Fit (train) the model on the training data
    # This is where the actual learning happens:
    #   - Each tree is trained on a random subset of data
    #   - Each tree makes predictions
    #   - Final prediction = majority vote across all trees
    model.fit(X_train, y_train)

    print("   ✅ Training complete!")

    # Print feature importance (which features contribute most to predictions)
    print("\n   📊 Feature Importance:")
    importances = model.feature_importances_
    for feature, importance in sorted(
        zip(FEATURE_COLUMNS, importances),
        key=lambda x: x[1],         # Sort by importance value
        reverse=True,                # Highest importance first
    ):
        bar = "█" * int(importance * 50)  # Visual bar
        print(f"     {feature:20s} {importance:.4f} {bar}")

    return model


def evaluate_model(model, X_test, y_test) -> dict:
    """
    Evaluate the trained model on the test set.

    Computes:
      - Overall accuracy
      - Per-class precision, recall, F1-score
      - Confusion matrix

    Args:
        model: Trained RandomForestClassifier
        X_test: Test features
        y_test: Test labels (ground truth)

    Returns:
        dict: Evaluation metrics
    """

    print("\n📈 Evaluating model on test set...")

    # Make predictions on the test set
    y_pred = model.predict(X_test)

    # Calculate overall accuracy
    accuracy = accuracy_score(y_test, y_pred)
    print(f"\n   Overall Accuracy: {accuracy:.4f} ({accuracy * 100:.1f}%)")

    # Print detailed classification report
    # Shows precision, recall, F1-score for each class
    label_names = ["down", "neutral", "up"]
    report = classification_report(y_test, y_pred, target_names=label_names)
    print(f"\n   Classification Report:")
    for line in report.split("\n"):
        print(f"   {line}")

    # Print confusion matrix
    # Shows how predictions compare to actual labels
    cm = confusion_matrix(y_test, y_pred)
    print(f"\n   Confusion Matrix:")
    print(f"              Predicted")
    print(f"              {'down':>6s} {'neutral':>7s} {'up':>6s}")
    for i, label in enumerate(label_names):
        row_str = " ".join(f"{val:>6d}" for val in cm[i])
        print(f"   Actual {label:>7s} {row_str}")

    return {
        "accuracy": accuracy,
        "confusion_matrix": cm,
    }


def save_model(model) -> None:
    """
    Save the trained model to disk using joblib serialization.

    joblib.dump() converts the model object into a binary file
    that can be loaded later with joblib.load(). This is more
    efficient than Python's pickle for large numpy arrays
    (which scikit-learn models contain internally).

    Args:
        model: Trained RandomForestClassifier to save
    """

    # Ensure the saved_models directory exists
    os.makedirs(os.path.dirname(MODEL_SAVE_PATH), exist_ok=True)

    # Serialize and save the model
    joblib.dump(model, MODEL_SAVE_PATH)
    print(f"\n💾 Model saved to: {MODEL_SAVE_PATH}")

    # Print file size
    file_size = os.path.getsize(MODEL_SAVE_PATH)
    print(f"   File size: {file_size / (1024 * 1024):.2f} MB")


# ============================================================
# MAIN EXECUTION
# ============================================================
# This block runs when you execute: python -m ml.train_model
# The if __name__ == "__main__" check ensures this code only runs
# when the script is executed directly, NOT when imported as a module.

if __name__ == "__main__":
    print("=" * 60)
    print("🏋️  ML Model Training Pipeline")
    print("=" * 60)

    try:
        # Step 1: Fetch data from yfinance
        raw_data = fetch_training_data()

        # Step 2: Engineer features and create labels
        X_train, X_test, y_train, y_test = prepare_training_data(raw_data)

        # Step 3: Train the model
        model = train_model(X_train, y_train)

        # Step 4: Evaluate on test set
        metrics = evaluate_model(model, X_test, y_test)

        # Step 5: Save the trained model
        save_model(model)

        print("\n" + "=" * 60)
        print("✅ Training pipeline completed successfully!")
        print("   The model is ready for use by the backend.")
        print("   Start the backend with: uvicorn backend.main:app --reload")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
