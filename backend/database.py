# ============================================================
# backend/database.py — Database Connection & Session Setup
# ============================================================
# This module sets up SQLAlchemy, which is an ORM (Object Relational Mapper).
# An ORM lets us interact with the database using Python classes & objects
# instead of writing raw SQL queries. For example:
#   - Instead of: "INSERT INTO users (name) VALUES ('Alice')"
#   - We write:   user = User(name="Alice"); session.add(user)
#
# Three key components created here:
#   1. Engine    — the connection to the database
#   2. Session   — a "workspace" for DB operations (add, query, commit)
#   3. Base      — parent class that all our DB models inherit from
# ============================================================

import os                                          # For creating directories
from sqlalchemy import create_engine               # Creates the database connection engine
from sqlalchemy.orm import sessionmaker, Session   # Creates session factory & type hint
from sqlalchemy.orm import declarative_base        # Base class for ORM models
from backend.config import settings                # Our app configuration


# ---- Step 1: Ensure the data directory exists ----
# SQLite stores data in a file. We need to make sure the directory
# for that file exists before SQLAlchemy tries to create it.
os.makedirs("data", exist_ok=True)  # exist_ok=True means "don't error if it already exists"


# ---- Step 2: Create the Database Engine ----
# The engine is the starting point for all SQLAlchemy database operations.
# It manages the connection pool and dialect (SQL syntax for the specific DB type).
#
# connect_args={"check_same_thread": False}:
#   SQLite by default only allows access from the thread that created it.
#   FastAPI uses multiple threads, so we disable this check.
#   (This is safe because SQLAlchemy manages connections properly.)
engine = create_engine(
    settings.database_url,                         # Connection string from our config (e.g., "sqlite:///./data/portfolio_rec.db")
    connect_args={"check_same_thread": False},     # Required for SQLite + FastAPI multi-threading
    echo=settings.debug,                           # When True, prints all SQL queries to console (great for debugging)
)


# ---- Step 3: Create the Session Factory ----
# A "session" is like a shopping cart for database operations:
#   1. Add items (INSERT), modify items (UPDATE), remove items (DELETE)
#   2. Commit to save all changes at once, or rollback to undo everything
#
# sessionmaker() returns a CLASS (not an instance). Each time we call
# SessionLocal(), we get a NEW session instance.
SessionLocal = sessionmaker(
    bind=engine,          # Connect sessions to our engine (database)
    autocommit=False,     # Don't auto-save — we explicitly call session.commit()
    autoflush=False,      # Don't auto-flush — we control when changes are sent to DB
)


# ---- Step 4: Create the Declarative Base ----
# All our ORM model classes (User, Portfolio, etc.) will inherit from Base.
# This Base class does the magic of mapping Python classes to database tables.
# When we call Base.metadata.create_all(engine), it creates all the tables.
Base = declarative_base()


# ---- Step 5: Dependency Injection for FastAPI ----
def get_db():
    """
    Generator function that provides a database session to each API request.

    FastAPI's dependency injection system calls this function for every request
    that needs a database connection. The 'yield' keyword makes this a generator:
      1. Before yield: create a new session
      2. yield: hand the session to the endpoint function
      3. After yield (finally): close the session, releasing the connection

    Usage in a router:
        @router.get("/users")
        def list_users(db: Session = Depends(get_db)):
            return db.query(User).all()

    Yields:
        Session: A SQLAlchemy database session
    """
    db = SessionLocal()  # Create a new session instance
    try:
        yield db         # Provide it to the FastAPI endpoint
    finally:
        db.close()       # ALWAYS close the session when done (even if an error occurred)
