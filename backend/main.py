# ============================================================
# backend/main.py — FastAPI Application Entry Point
# ============================================================
# This is the MAIN FILE that creates and configures the FastAPI
# application. It's the file you point uvicorn to when starting
# the server: uvicorn backend.main:app --reload
#
# Responsibilities:
#   1. Create the FastAPI application instance
#   2. Configure CORS middleware (so the Streamlit frontend can call the API)
#   3. Register all routers (groups of endpoints)
#   4. Create database tables on startup
#   5. Load the ML model on startup
#   6. Define a root health-check endpoint
# ============================================================

from fastapi import FastAPI                          # The main FastAPI class
from fastapi.middleware.cors import CORSMiddleware   # Cross-Origin Resource Sharing middleware
from contextlib import asynccontextmanager           # For startup/shutdown lifecycle events
from backend.config import settings                  # Application settings
from backend.database import engine, Base            # Database engine & base class
from backend.models import (                         # Import all models so tables are registered
    User, Portfolio, Allocation, StockCache, Prediction
)
from backend.routers import users, portfolio, stocks, insights  # All API routers
from backend.services.ml_predictor import load_model             # ML model loader


# ============================================================
# APPLICATION LIFECYCLE (Startup & Shutdown)
# ============================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages application startup and shutdown events.

    @asynccontextmanager makes this a context manager that:
      - Runs code BEFORE 'yield' on startup
      - Runs code AFTER 'yield' on shutdown

    This replaces the deprecated @app.on_event("startup") approach.
    """

    # ---- STARTUP ----
    print("🚀 Starting AI Portfolio Recommendation System...")

    # Create all database tables if they don't exist
    # Base.metadata.create_all() reads all the ORM models that inherit from Base
    # and creates corresponding tables in the database (CREATE TABLE IF NOT EXISTS)
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created/verified")

    # Try to load the trained ML model
    # If the model file doesn't exist, predictions will use the heuristic fallback
    load_model()

    print("✅ Application ready!")
    print(f"📖 API docs: http://localhost:{settings.api_port}/docs")

    yield  # Application is running — handle requests

    # ---- SHUTDOWN ----
    print("👋 Shutting down application...")


# ============================================================
# CREATE THE FASTAPI APPLICATION
# ============================================================
app = FastAPI(
    title=settings.app_name,                                    # Shown in Swagger UI header
    version=settings.app_version,                               # API version
    description=(                                               # Shown in Swagger UI
        "🤖 AI-powered financial advisor that provides personalized "
        "portfolio recommendations, risk analysis, and stock trend predictions."
    ),
    lifespan=lifespan,                                          # Register lifecycle manager
    docs_url="/docs",                                           # Swagger UI URL
    redoc_url="/redoc",                                         # ReDoc alternative docs URL
)


# ============================================================
# CORS MIDDLEWARE
# ============================================================
# CORS (Cross-Origin Resource Sharing) controls which websites can call our API.
#
# By default, browsers block requests from one origin (domain) to another.
# Since our Streamlit frontend (localhost:8501) needs to call the FastAPI
# backend (localhost:8000), we must explicitly allow this cross-origin access.
#
# allow_origins=["*"] means "allow ALL origins" — fine for development.
# In production, you'd restrict this to your actual frontend domain.
app.add_middleware(
    CORSMiddleware,                    # The middleware class to add
    allow_origins=["*"],               # Which origins can make requests (* = all)
    allow_credentials=True,            # Allow cookies in cross-origin requests
    allow_methods=["*"],               # Allow all HTTP methods (GET, POST, PUT, DELETE)
    allow_headers=["*"],               # Allow all HTTP headers
)


# ============================================================
# REGISTER ROUTERS
# ============================================================
# Each router.include_router() call registers a group of endpoints.
# The prefix and tags defined in each router are used.
app.include_router(users.router)       # /api/users/*       — User management & risk profiling
app.include_router(portfolio.router)   # /api/portfolio/*    — Portfolio recommendations
app.include_router(stocks.router)      # /api/stocks/*       — Stock market data
app.include_router(insights.router)    # /api/insights/*     — AI insights & ML predictions


# ============================================================
# ROOT ENDPOINT — Health Check
# ============================================================
@app.get(
    "/",
    tags=["Health"],                    # Group in Swagger docs
    summary="API health check",
)
def root():
    """
    Root endpoint — confirms the API is running.

    Useful for:
      - Health checks from load balancers
      - Verifying the server is up
      - Quick smoke test during development
    """
    return {
        "message": "🤖 AI Portfolio Recommendation System is running!",
        "version": settings.app_version,
        "docs": "/docs",                # Point users to the API documentation
    }
