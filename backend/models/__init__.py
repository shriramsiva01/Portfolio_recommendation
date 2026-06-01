# ============================================================
# backend/models/__init__.py — Model Package Initialization
# ============================================================
# This file makes the 'models' folder a Python package AND
# imports all model classes so they can be accessed easily:
#   from backend.models import User, Portfolio, Allocation
#
# Importing models here also ensures SQLAlchemy "sees" them
# when we call Base.metadata.create_all() to create tables.
# ============================================================

from backend.models.user import User                            # User table model
from backend.models.portfolio import Portfolio, Allocation      # Portfolio & allocation models
from backend.models.stock import StockCache, Prediction         # Stock cache & prediction models

# __all__ defines what gets exported when someone does "from backend.models import *"
__all__ = ["User", "Portfolio", "Allocation", "StockCache", "Prediction"]
