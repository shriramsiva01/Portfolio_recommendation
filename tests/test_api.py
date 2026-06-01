# ============================================================
# tests/test_api.py — API Integration Tests
# ============================================================
# Tests the FastAPI endpoints using FastAPI's built-in TestClient.
#
# TestClient simulates HTTP requests without starting a real server.
# This allows testing the full request-response cycle, including
# routing, validation, database operations, and serialization.
#
# Run with: pytest tests/test_api.py -v
# ============================================================

import pytest                                            # Test framework
from fastapi.testclient import TestClient                # Simulates HTTP requests to FastAPI
from backend.main import app                             # The FastAPI application
from backend.database import Base, engine, SessionLocal  # Database components


# ---- Create a TestClient ----
# TestClient wraps the FastAPI app and lets us call endpoints
# with client.get(), client.post(), etc.
client = TestClient(app)


# ---- Test Fixtures ----
# pytest fixtures run before each test to set up preconditions

@pytest.fixture(autouse=True)
def setup_database():
    """
    Create all database tables before each test and drop them after.

    autouse=True means this fixture runs automatically for every test
    in this file — no need to pass it as a parameter.

    yield separates setup (before) from teardown (after).
    """
    # Setup: create all tables
    Base.metadata.create_all(bind=engine)

    yield  # Test runs here

    # Teardown: drop all tables (clean slate for next test)
    Base.metadata.drop_all(bind=engine)


class TestHealthEndpoint:
    """Tests for the root health check endpoint."""

    def test_root_returns_200(self):
        """GET / should return 200 OK."""
        response = client.get("/")

        assert response.status_code == 200

    def test_root_returns_message(self):
        """GET / should return a JSON response with a message."""
        response = client.get("/")
        data = response.json()

        assert "message" in data
        assert "running" in data["message"].lower()


class TestUserEndpoints:
    """Tests for /api/users endpoints."""

    def test_register_user(self):
        """POST /api/users/register should create a new user."""
        response = client.post(
            "/api/users/register",
            json={"name": "Test User", "email": "test@example.com"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test User"
        assert data["email"] == "test@example.com"
        assert "id" in data

    def test_register_duplicate_email(self):
        """POST /api/users/register with existing email should return 400."""
        # Register first user
        client.post(
            "/api/users/register",
            json={"name": "User 1", "email": "dup@example.com"},
        )

        # Try to register with same email
        response = client.post(
            "/api/users/register",
            json={"name": "User 2", "email": "dup@example.com"},
        )

        assert response.status_code == 400

    def test_get_user(self):
        """GET /api/users/{id} should return user details."""
        # First create a user
        create_response = client.post(
            "/api/users/register",
            json={"name": "Alice", "email": "alice@example.com"},
        )
        user_id = create_response.json()["id"]

        # Then retrieve them
        response = client.get(f"/api/users/{user_id}")

        assert response.status_code == 200
        assert response.json()["name"] == "Alice"

    def test_get_nonexistent_user(self):
        """GET /api/users/99999 should return 404."""
        response = client.get("/api/users/99999")

        assert response.status_code == 404

    def test_submit_risk_profile(self):
        """POST /api/users/{id}/risk-profile should compute risk profile."""
        # Create a user first
        create_response = client.post(
            "/api/users/register",
            json={"name": "Bob", "email": "bob@example.com"},
        )
        user_id = create_response.json()["id"]

        # Submit risk questionnaire
        response = client.post(
            f"/api/users/{user_id}/risk-profile",
            json={
                "investment_horizon": 3,
                "loss_tolerance": 2,
                "income_stability": 3,
                "investment_experience": 2,
                "primary_goal": 3,
                "age_range": 3,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "risk_level" in data
        assert "risk_score" in data
        assert data["risk_level"] in ["low", "medium", "high"]


class TestPortfolioEndpoints:
    """Tests for /api/portfolio endpoints."""

    def _create_user_with_risk_profile(self):
        """Helper: create a user and set their risk profile."""
        # Register
        resp = client.post(
            "/api/users/register",
            json={"name": "Charlie", "email": f"charlie{id(self)}@example.com"},
        )
        user_id = resp.json()["id"]

        # Set risk profile
        client.post(
            f"/api/users/{user_id}/risk-profile",
            json={
                "investment_horizon": 4,
                "loss_tolerance": 4,
                "income_stability": 4,
                "investment_experience": 4,
                "primary_goal": 4,
                "age_range": 4,
            },
        )

        return user_id

    def test_generate_portfolio(self):
        """POST /api/portfolio/recommend/{id} should create a portfolio."""
        user_id = self._create_user_with_risk_profile()

        response = client.post(f"/api/portfolio/recommend/{user_id}")

        assert response.status_code == 201
        data = response.json()
        assert "portfolio_name" in data
        assert "allocations" in data
        assert len(data["allocations"]) > 0

    def test_generate_portfolio_without_risk_profile(self):
        """Should return 400 if user hasn't completed risk questionnaire."""
        # Register user without risk profile
        resp = client.post(
            "/api/users/register",
            json={"name": "NoRisk", "email": "norisk@example.com"},
        )
        user_id = resp.json()["id"]

        response = client.post(f"/api/portfolio/recommend/{user_id}")

        assert response.status_code == 400

    def test_get_user_portfolios(self):
        """GET /api/portfolio/{user_id} should return list of portfolios."""
        user_id = self._create_user_with_risk_profile()

        # Generate a portfolio first
        client.post(f"/api/portfolio/recommend/{user_id}")

        # Get all portfolios
        response = client.get(f"/api/portfolio/{user_id}")

        assert response.status_code == 200
        assert isinstance(response.json(), list)
        assert len(response.json()) >= 1
