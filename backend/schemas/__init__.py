# ============================================================
# backend/schemas/__init__.py — Schema Package Initialization
# ============================================================
# Imports all Pydantic schemas for easy access:
#   from backend.schemas import UserCreate, UserResponse, etc.
# ============================================================

from backend.schemas.user import (
    UserCreate, UserResponse,
    RiskToleranceRequest, RiskQuestionnaireRequest, RiskProfileResponse,
)
from backend.schemas.portfolio import (
    PortfolioResponse, AllocationResponse, PortfolioDetailResponse,
    PortfolioRecommendRequest,
)
from backend.schemas.stock import (
    StockInfoResponse, StockHistoryResponse, PredictionResponse, InsightResponse,
)

__all__ = [
    "UserCreate", "UserResponse",
    "RiskToleranceRequest", "RiskQuestionnaireRequest", "RiskProfileResponse",
    "PortfolioResponse", "AllocationResponse", "PortfolioDetailResponse",
    "PortfolioRecommendRequest",
    "StockInfoResponse", "StockHistoryResponse", "PredictionResponse", "InsightResponse",
]
