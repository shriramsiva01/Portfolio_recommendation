# ============================================================
# backend/routers/insights.py — Insights, Predictions & ML Analysis API
# ============================================================
# Handles AI-generated insights for stocks and portfolios,
# ML-based trend predictions, portfolio scoring, stock trend
# analysis, and AI narrative generation.
#
# ENDPOINTS:
#   GET  /api/insights/{ticker}                     — AI stock insight
#   GET  /api/insights/portfolio/{id}               — AI portfolio insight
#   GET  /api/insights/portfolio/{id}/narrative     — Full AI narrative
#   POST /api/predictions/{ticker}                  — Run ML trend prediction
#   GET  /api/predictions/{ticker}/latest           — Get latest prediction
#   GET  /api/analysis/trend/{ticker}               — Full stock trend analysis
#   GET  /api/analysis/score/{portfolio_id}         — Portfolio quality score
# ============================================================

from fastapi import APIRouter, Depends, HTTPException         # FastAPI tools
from sqlalchemy.orm import Session                             # Database session
from backend.database import get_db                            # DB dependency injection
from backend.schemas.stock import (                           # Pydantic schemas
    InsightResponse,
    PredictionResponse,
)
from backend.services.insight_generator import (              # Insight service
    generate_stock_insight,
    generate_portfolio_insight,
)
from backend.services.ml_predictor import predict_trend        # ML prediction service
from backend.utils.helpers import validate_ticker              # Ticker validation
from backend.models.stock import Prediction                    # Prediction ORM model
from backend.models.portfolio import Portfolio                 # Portfolio ORM model
from ml.portfolio_scorer import score_portfolio                # Portfolio scoring engine
from ml.trend_analyzer import analyze_stock_trend              # Stock trend analysis
from backend.services.ai_narrator import generate_portfolio_narrative  # AI narrative generator


# ---- Create the Router ----
# We use two tags to separate insights from predictions in Swagger docs
router = APIRouter(
    tags=["Insights & Predictions"],
)


# ============================================================
# GET /api/insights/{ticker} — Stock insight
# ============================================================
@router.get(
    "/api/insights/{ticker}",
    response_model=InsightResponse,
    summary="Get AI-generated stock insight",
)
def get_stock_insight(
    ticker: str,                                   # From URL path
):
    """
    Generate an AI-style analysis for a specific stock.

    Analyzes the stock's financial metrics (P/E ratio, market cap,
    beta, dividend yield, 52-week position) and generates structured
    recommendations with risk factors.

    **Example:** `GET /api/insights/AAPL`
    """

    try:
        clean_ticker = validate_ticker(ticker)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        # Generate insight using the service layer
        insight = generate_stock_insight(clean_ticker)
        return insight
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate insight for '{ticker}': {str(e)}",
        )


# ============================================================
# GET /api/insights/portfolio/{portfolio_id} — Portfolio insight
# ============================================================
@router.get(
    "/api/insights/portfolio/{portfolio_id}",
    response_model=InsightResponse,
    summary="Get AI-generated portfolio insight",
)
def get_portfolio_insight(
    portfolio_id: int,                             # From URL path
    db: Session = Depends(get_db),
):
    """
    Generate an AI-style analysis for an entire portfolio.

    Analyzes the portfolio's diversification, risk profile,
    and individual holdings to generate portfolio-level insights
    with recommendations.

    **Example:** `GET /api/insights/portfolio/1`
    """

    try:
        insight = generate_portfolio_insight(portfolio_id, db)
        return insight
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate portfolio insight: {str(e)}",
        )


# ============================================================
# POST /api/predictions/{ticker} — Run ML prediction
# ============================================================
@router.post(
    "/api/predictions/{ticker}",
    response_model=PredictionResponse,
    summary="Run ML trend prediction for a stock",
)
def run_prediction(
    ticker: str,                                   # From URL path
    db: Session = Depends(get_db),
):
    """
    Run an ML model prediction for a stock's price trend.

    Fetches recent historical data, computes technical indicators
    (SMA, RSI, MACD, etc.), and feeds them into a trained Random Forest
    classifier to predict whether the price will go up, down, or stay neutral.

    If no trained model is available, falls back to a heuristic-based
    prediction using moving average crossover signals.

    The prediction is saved to the database for historical tracking.

    **Example:** `POST /api/predictions/AAPL`
    """

    try:
        clean_ticker = validate_ticker(ticker)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        # Run prediction using the service layer
        result = predict_trend(clean_ticker, db=db)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed for '{ticker}': {str(e)}",
        )


# ============================================================
# GET /api/predictions/{ticker}/latest — Get latest prediction
# ============================================================
@router.get(
    "/api/predictions/{ticker}/latest",
    response_model=PredictionResponse,
    summary="Get latest prediction for a stock",
)
def get_latest_prediction(
    ticker: str,                                   # From URL path
    db: Session = Depends(get_db),
):
    """
    Retrieve the most recent ML prediction for a specific stock.

    Returns the latest prediction from the database. If no prediction
    exists, returns a 404 error.

    **Example:** `GET /api/predictions/AAPL/latest`
    """

    try:
        clean_ticker = validate_ticker(ticker)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Query the database for the most recent prediction for this ticker
    prediction = (
        db.query(Prediction)                                    # SELECT * FROM predictions
        .filter(Prediction.ticker == clean_ticker)              # WHERE ticker = 'AAPL'
        .order_by(Prediction.created_at.desc())                 # ORDER BY created_at DESC
        .first()                                                # LIMIT 1
    )

    if not prediction:
        raise HTTPException(
            status_code=404,
            detail=f"No predictions found for '{clean_ticker}'. "
                   f"Run POST /api/predictions/{clean_ticker} first.",
        )

    # Convert ORM object to response format
    return PredictionResponse(
        ticker=prediction.ticker,
        prediction_date=prediction.prediction_date.isoformat(),
        trend=prediction.trend,
        confidence=prediction.confidence,
        model_version=prediction.model_version or "v1.0",
    )


# ============================================================
# GET /api/analysis/trend/{ticker} — Full stock trend analysis
# ============================================================
@router.get(
    "/api/analysis/trend/{ticker}",
    summary="Full stock trend analysis with momentum, volatility, and forecast",
    tags=["ML Analysis"],
)
def get_trend_analysis(ticker: str):
    """
    Perform comprehensive trend analysis on a stock.

    Returns:
      - **Momentum Score** (0-100) — Is the stock trending up or down?
      - **Volatility Profile** — How risky is this stock?
      - **Support/Resistance** — Key price levels to watch
      - **Performance Forecast** — Projected 30-day price range
      - **Trend Signals** — 5-point technical analysis checklist
      - **Overall Trend** — bullish / bearish / neutral
      - **Explanation** — Human-readable analysis summary

    **Example:** `GET /api/analysis/trend/AAPL`

    This is the most detailed analysis endpoint — combines multiple
    indicators into a comprehensive stock report.
    """

    try:
        clean_ticker = validate_ticker(ticker)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        # Run the full trend analysis using the ML module
        analysis = analyze_stock_trend(clean_ticker)
        return analysis
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Trend analysis failed for '{ticker}': {str(e)}",
        )


# ============================================================
# GET /api/analysis/score/{portfolio_id} — Portfolio quality score
# ============================================================
@router.get(
    "/api/analysis/score/{portfolio_id}",
    summary="Score a portfolio's quality across 5 dimensions",
    tags=["ML Analysis"],
)
def get_portfolio_score(
    portfolio_id: int,
    db: Session = Depends(get_db),
):
    """
    Generate a comprehensive quality score for a portfolio.

    Evaluates 5 dimensions:
      - **Diversification** (30%) — Spread across asset classes
      - **Risk-Return** (25%) — Sharpe-like ratio analysis
      - **Concentration** (20%) — Position sizing
      - **Balance** (15%) — Even distribution of weights
      - **Size** (10%) — Number of holdings

    Returns:
      - Overall score (0-100) and letter grade (A+ to D)
      - Individual dimension scores
      - Strengths and weaknesses
      - Human-readable explanation

    **Example:** `GET /api/analysis/score/1`
    """

    # Load the portfolio from the database
    portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()

    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail=f"Portfolio with ID {portfolio_id} not found.",
        )

    if not portfolio.allocations:
        raise HTTPException(
            status_code=400,
            detail="Portfolio has no allocations to score.",
        )

    # Convert ORM allocations to dicts for the scoring engine
    # The scorer expects: [{"ticker": "AAPL", "asset_class": "equity", "weight": 15.0}]
    alloc_dicts = [
        {
            "ticker": a.ticker,
            "asset_class": a.asset_class,
            "weight": a.weight,
        }
        for a in portfolio.allocations
    ]

    # Determine the user's risk level for context-aware scoring
    risk_level = "medium"  # Default
    if portfolio.user and portfolio.user.risk_level:
        risk_level = portfolio.user.risk_level

    try:
        # Run the scoring engine
        score_result = score_portfolio(
            allocations=alloc_dicts,
            expected_return=portfolio.expected_return or 0,
            risk_metric=portfolio.risk_metric or 0,
            risk_level=risk_level,
        )

        # Add portfolio metadata to the response
        score_result["portfolio_id"] = portfolio_id
        score_result["portfolio_name"] = portfolio.portfolio_name

        return score_result

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Scoring failed for portfolio {portfolio_id}: {str(e)}",
        )


# ============================================================
# GET /api/insights/portfolio/{portfolio_id}/narrative — Full AI narrative
# ============================================================
@router.get(
    "/api/insights/portfolio/{portfolio_id}/narrative",
    summary="Generate full AI investment narrative for a portfolio",
    tags=["AI Narratives"],
)
def get_portfolio_narrative(
    portfolio_id: int,
    db: Session = Depends(get_db),
):
    """
    Generate a comprehensive, natural-language investment narrative
    for a portfolio.

    Returns professional explanations covering:
      - **Portfolio Overview** — Executive summary of the strategy
      - **Risk Explanation** — Why this risk level was chosen
      - **Diversification Rationale** — Why assets are spread this way
      - **Allocation Reasoning** — Per-stock analysis of why each was selected
      - **Strengths Summary** — What's working well
      - **Weaknesses Summary** — Areas to improve
      - **Full Narrative** — Complete investment report

    **Example:** `GET /api/insights/portfolio/1/narrative`
    """

    # Load the portfolio with its allocations and user
    portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()

    if not portfolio:
        raise HTTPException(
            status_code=404,
            detail=f"Portfolio with ID {portfolio_id} not found.",
        )

    if not portfolio.allocations:
        raise HTTPException(
            status_code=400,
            detail="Portfolio has no allocations to analyze.",
        )

    # Build allocation dicts for the narrator
    alloc_dicts = [
        {
            "ticker": a.ticker,
            "asset_class": a.asset_class,
            "weight": a.weight,
            "dollar_amount": a.dollar_amount,
        }
        for a in portfolio.allocations
    ]

    # Get user's risk info
    risk_level = "medium"
    risk_score = None
    if portfolio.user:
        risk_level = portfolio.user.risk_level or "medium"
        risk_score = portfolio.user.risk_score

    try:
        narrative = generate_portfolio_narrative(
            portfolio_name=portfolio.portfolio_name,
            risk_level=risk_level,
            expected_return=portfolio.expected_return or 0,
            risk_metric=portfolio.risk_metric or 0,
            allocations=alloc_dicts,
            investment_amount=portfolio.investment_amount,
            risk_score=risk_score,
        )

        # Add portfolio metadata
        narrative["portfolio_id"] = portfolio_id
        narrative["portfolio_name"] = portfolio.portfolio_name

        return narrative

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Narrative generation failed: {str(e)}",
        )
