# ============================================================
# backend/models/user.py — User Database Model
# ============================================================
# This file defines the User ORM model. Each instance of the
# User class represents one row in the 'users' database table.
#
# SQLAlchemy maps class attributes to table columns:
#   User.name  →  users.name column
#   User.email →  users.email column
# ============================================================

from sqlalchemy import Column, Integer, String, DateTime, Float  # Column types for the table
from sqlalchemy.orm import relationship                           # Defines relationships between tables
from datetime import datetime                                     # For setting default timestamps
from backend.database import Base                                 # The base class all models inherit from


class User(Base):
    """
    Represents a user of the financial advisor system.

    Each user has a risk profile (determined by the questionnaire)
    and can have multiple portfolios recommended to them.

    Table name: 'users'
    """

    # __tablename__ tells SQLAlchemy what to name the actual database table.
    # Without this, SQLAlchemy would use the class name 'User' as the table name.
    __tablename__ = "users"

    # ---- Primary Key ----
    # Every table needs a primary key — a unique identifier for each row.
    # autoincrement=True means the database automatically assigns 1, 2, 3, ...
    id = Column(
        Integer,                # Data type: whole number
        primary_key=True,       # This column is the primary key
        autoincrement=True,     # Auto-assigns incrementing values (1, 2, 3, ...)
        index=True,             # Creates a database index for faster lookups by ID
    )

    # ---- User Information ----
    # nullable=False means this column CANNOT be empty (SQL: NOT NULL)
    name = Column(
        String(100),            # Text column, max 100 characters
        nullable=False,         # Name is required — can't create a user without it
    )

    email = Column(
        String(255),            # Text column, max 255 characters (standard for emails)
        unique=True,            # No two users can have the same email address
        nullable=False,         # Email is required
        index=True,             # Index for fast lookups (e.g., "find user by email")
    )

    # ---- Risk Profile ----
    # These fields are set AFTER the user completes the risk questionnaire.
    # nullable=True means they can be empty initially.
    risk_level = Column(
        String(20),             # One of: "low", "medium", "high"
        nullable=True,          # Null until the user takes the questionnaire
        default=None,           # Default value is None (not yet assessed)
    )

    risk_score = Column(
        Float,                  # Decimal number (e.g., 3.5 out of 10)
        nullable=True,          # Null until computed
        default=None,           # No score until questionnaire is completed
    )

    # ---- Investment Amount ----
    # How much money (in USD) the user wants to invest.
    # This is used to calculate dollar amounts for each allocation.
    # Example: investment_amount=10000 with 25% AAPL → $2,500 in AAPL
    investment_amount = Column(
        Float,                  # Dollar amount (e.g., 10000.00)
        nullable=True,          # Optional — can be set during registration or later
        default=None,           # No amount until user specifies it
    )

    # ---- Timestamps ----
    # default=datetime.utcnow means this is automatically set when a new row is created.
    # Note: we pass the FUNCTION (datetime.utcnow), not the result (datetime.utcnow()).
    # If we called it with (), every row would get the same timestamp (when the code loaded).
    created_at = Column(
        DateTime,                        # Date + time column
        default=datetime.utcnow,         # Auto-set to current UTC time on creation
        nullable=False,                  # Always has a value
    )

    # ---- Relationships ----
    # This doesn't create a column — it tells SQLAlchemy that a User HAS MANY Portfolios.
    # back_populates="user" means Portfolio.user points back to this User.
    # cascade="all, delete-orphan" means if we delete a User, all their Portfolios are also deleted.
    portfolios = relationship(
        "Portfolio",                     # Related model class name (as a string)
        back_populates="user",           # The attribute on Portfolio that points back here
        cascade="all, delete-orphan",    # Delete portfolios when user is deleted
        lazy="selectin",                 # Load portfolios eagerly (in the same query)
    )

    def __repr__(self) -> str:
        """
        Developer-friendly string representation of a User object.
        Shown when you print a User instance in the console:
            >>> print(user)
            <User(id=1, name='Alice', risk_level='medium')>
        """
        return f"<User(id={self.id}, name='{self.name}', risk_level='{self.risk_level}')>"
