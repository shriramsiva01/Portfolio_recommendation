# ============================================================
# backend/config.py — Application Configuration
# ============================================================
# This module loads configuration from environment variables
# (defined in .env file) using Pydantic's BaseSettings.
# BaseSettings automatically reads from .env and provides
# type validation — if a value is missing or wrong type, it
# raises a clear error at startup instead of failing later.
# ============================================================

from pydantic_settings import BaseSettings  # Pydantic v2 settings class for .env loading
from functools import lru_cache              # Caches the function result so config is loaded only once


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables / .env file.

    Each attribute becomes a setting. Pydantic reads the .env file,
    matches variable names (case-insensitive), and casts to the declared type.
    Default values are used if the variable is not found in the environment.
    """

    # --- Application Metadata ---
    app_name: str = "AI Portfolio Recommendation System"  # Name shown in API docs
    app_version: str = "1.0.0"                            # Current version
    debug: bool = True                                     # Enables detailed error pages

    # --- Database ---
    # SQLite URL points to a file in the data/ folder
    # "sqlite:///./data/portfolio_rec.db" means:
    #   sqlite:///  → SQLite driver
    #   ./data/     → relative path from project root
    #   portfolio_rec.db → the actual database file
    database_url: str = "sqlite:///./data/portfolio_rec.db"

    # --- Server ---
    api_host: str = "0.0.0.0"   # 0.0.0.0 means "listen on all network interfaces"
    api_port: int = 8000         # Port number for the FastAPI server

    # --- Frontend ---
    backend_url: str = "http://localhost:8000"  # URL the Streamlit app uses to call our API

    class Config:
        """
        Inner Config class tells Pydantic WHERE to find the .env file
        and how to handle variable naming.
        """
        env_file = ".env"          # Look for a .env file in the current working directory
        env_file_encoding = "utf-8" # Read the .env file as UTF-8 text
        case_sensitive = False      # DATABASE_URL and database_url both work


@lru_cache()  # This decorator caches the result — Settings() is created only once
def get_settings() -> Settings:
    """
    Factory function that returns the application settings.

    Using @lru_cache means the Settings object is created on the first call
    and then reused for all subsequent calls. This avoids re-reading the
    .env file every time we need a setting.

    Returns:
        Settings: The application configuration object
    """
    return Settings()


# Create a module-level reference for easy importing:
#   from backend.config import settings
#   print(settings.database_url)
settings = get_settings()
