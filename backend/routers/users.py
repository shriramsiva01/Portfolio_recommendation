# ============================================================
# backend/routers/users.py — User API Endpoints
# ============================================================
# This file defines all API routes related to user management
# and risk profiling. Routes are organized under the /api/users prefix.
#
# ARCHITECTURE PATTERN:
#   Router (this file) → receives HTTP request
#   ↓ validates input using Pydantic schemas
#   ↓ calls service layer for business logic
#   ↓ returns response shaped by Pydantic schema
#
# This keeps routers THIN — they only handle HTTP concerns.
# All logic lives in the services layer.
#
# ENDPOINTS:
#   POST /api/users/register               — Create a new user (with optional risk + investment)
#   GET  /api/users/{user_id}              — Get user profile
#   POST /api/users/{user_id}/risk-profile — Submit 6-question risk questionnaire
#   POST /api/users/{user_id}/risk-tolerance — Quick risk tolerance (low/medium/high)
#   GET  /api/users/{user_id}/risk-profile — Get current risk profile
# ============================================================

from fastapi import APIRouter, Depends, HTTPException, status  # FastAPI routing tools
from sqlalchemy.orm import Session                              # Database session type
from backend.database import get_db                             # Dependency injection for DB
from backend.models.user import User                            # User ORM model
from backend.schemas.user import (                             # Pydantic schemas
    UserCreate,                                                 # Request schema for creating a user
    UserResponse,                                               # Response schema for user data
    RiskQuestionnaireRequest,                                   # Request schema for risk quiz
    RiskToleranceRequest,                                       # Request schema for simple risk input
    RiskProfileResponse,                                        # Response schema for risk profile
)
from backend.services.risk_profiler import (                   # Risk calculation service
    profile_user_risk,
    get_risk_description,
)


# ---- Create the Router ----
# APIRouter groups related endpoints together.
# prefix="/api/users" means all routes in this file start with /api/users
# tags=["Users"] groups these endpoints in the Swagger docs UI
router = APIRouter(
    prefix="/api/users",    # URL prefix for all routes in this file
    tags=["Users"],         # Swagger UI grouping label
)


# ============================================================
# POST /api/users/register — Create a new user
# ============================================================
@router.post(
    "/register",                          # Route path (full: /api/users/register)
    response_model=UserResponse,          # Shape of the response JSON
    status_code=status.HTTP_201_CREATED,  # Return 201 (Created) on success
    summary="Register a new user",        # Short description in Swagger docs
)
def register_user(
    user_data: UserCreate,                # Request body — validated by Pydantic
    db: Session = Depends(get_db),        # Database session — injected by FastAPI
):
    """
    Create a new user account.

    Accepts name, email, and optionally an investment amount and risk tolerance.
    If risk_tolerance is provided (low/medium/high), the risk profile is set
    immediately — no need for the 6-question questionnaire.

    **Request Body:**
    ```json
    {
        "name": "Alice Johnson",
        "email": "alice@example.com",
        "investment_amount": 10000.00,
        "risk_tolerance": "medium"
    }
    ```

    The investment_amount and risk_tolerance fields are optional.
    """

    # Step 1: Check if email already exists
    # db.query(User) creates a SELECT query on the users table
    # .filter() adds a WHERE clause
    # .first() returns the first result or None
    existing_user = db.query(User).filter(User.email == user_data.email).first()

    if existing_user:
        # Raise a 400 error if email is already taken
        # HTTPException automatically returns a JSON error response
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{user_data.email}' is already registered.",
        )

    # Step 2: Create a new User ORM object with basic fields
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        investment_amount=user_data.investment_amount,  # May be None
    )

    # Step 3: If risk_tolerance was provided, set it directly
    # This is the "quick mode" — user says "I'm medium risk" without the questionnaire
    if user_data.risk_tolerance:
        # Validate the risk tolerance value
        valid_levels = ["low", "medium", "high"]
        risk_level = user_data.risk_tolerance.lower().strip()

        if risk_level not in valid_levels:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid risk_tolerance '{user_data.risk_tolerance}'. "
                       f"Must be one of: {valid_levels}",
            )

        # Map direct risk tolerance to a numeric score
        # These are the midpoints of each risk range
        score_map = {"low": 2.5, "medium": 5.0, "high": 8.0}

        new_user.risk_level = risk_level
        new_user.risk_score = score_map[risk_level]

    # Step 4: Add to database
    db.add(new_user)     # Stage for insertion (SQL: INSERT INTO users ...)
    db.commit()          # Save to database
    db.refresh(new_user) # Reload from DB to get auto-generated fields (id, created_at)

    # Step 5: Return the created user
    # FastAPI automatically converts the ORM object to JSON using UserResponse schema
    return new_user


# ============================================================
# GET /api/users/{user_id} — Get user profile
# ============================================================
@router.get(
    "/{user_id}",                         # Path parameter — {user_id} is a variable
    response_model=UserResponse,
    summary="Get user profile",
)
def get_user(
    user_id: int,                         # Extracted from the URL path
    db: Session = Depends(get_db),
):
    """
    Retrieve a user's profile by their ID.

    Returns user information including their risk profile and investment amount.
    """

    # Query the database for the user with this ID
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        # Return 404 if user doesn't exist
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    return user


# ============================================================
# POST /api/users/{user_id}/risk-tolerance — Set risk tolerance directly
# ============================================================
@router.post(
    "/{user_id}/risk-tolerance",
    response_model=RiskProfileResponse,
    summary="Set risk tolerance directly (simple mode)",
)
def set_risk_tolerance(
    user_id: int,                                 # From URL path
    request: RiskToleranceRequest,                # From request body
    db: Session = Depends(get_db),
):
    """
    Set the user's risk profile directly by specifying low/medium/high.

    This is a SIMPLER alternative to the 6-question questionnaire.
    Useful when the user already knows their risk tolerance.

    Also accepts an optional investment_amount to update the user's profile.

    **Request Body:**
    ```json
    {
        "risk_tolerance": "medium",
        "investment_amount": 10000.00
    }
    ```
    """

    # Step 1: Verify the user exists
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Step 2: Validate the risk tolerance value
    valid_levels = ["low", "medium", "high"]
    risk_level = request.risk_tolerance.lower().strip()

    if risk_level not in valid_levels:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid risk_tolerance '{request.risk_tolerance}'. "
                   f"Must be one of: {valid_levels}",
        )

    # Step 3: Map risk tolerance to a numeric score
    # These are representative scores in the middle of each risk band
    score_map = {"low": 2.5, "medium": 5.0, "high": 8.0}

    # Step 4: Update the user's profile
    user.risk_level = risk_level
    user.risk_score = score_map[risk_level]

    # Update investment amount if provided
    if request.investment_amount is not None:
        user.investment_amount = request.investment_amount

    db.commit()
    db.refresh(user)

    # Step 5: Get the description for this risk level
    description = get_risk_description(risk_level)

    # Step 6: Return the risk profile response
    return RiskProfileResponse(
        user_id=user.id,
        risk_level=risk_level,
        risk_score=score_map[risk_level],
        description=description,
        investment_amount=user.investment_amount,
    )


# ============================================================
# POST /api/users/{user_id}/risk-profile — Submit risk questionnaire
# ============================================================
@router.post(
    "/{user_id}/risk-profile",
    response_model=RiskProfileResponse,
    summary="Submit risk questionnaire (detailed mode)",
)
def submit_risk_profile(
    user_id: int,                                 # From URL path
    answers: RiskQuestionnaireRequest,             # From request body
    db: Session = Depends(get_db),
):
    """
    Submit risk assessment questionnaire answers and compute the user's risk profile.

    Takes 6 answers (each 1-4) and returns the computed risk level,
    score, and description. Also updates the user's record in the database.

    Optionally includes investment_amount.

    **Request Body:**
    ```json
    {
        "investment_horizon": 3,
        "loss_tolerance": 2,
        "income_stability": 4,
        "investment_experience": 2,
        "primary_goal": 3,
        "age_range": 3,
        "investment_amount": 10000.00
    }
    ```
    """

    # Step 1: Verify the user exists
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Step 2: Calculate the risk profile using the service layer
    # profile_user_risk() returns: {"risk_score": 7.2, "risk_level": "high", "description": "..."}
    risk_result = profile_user_risk(answers)

    # Step 3: Update the user's risk profile in the database
    user.risk_level = risk_result["risk_level"]
    user.risk_score = risk_result["risk_score"]

    # Update investment amount if provided with the questionnaire
    if answers.investment_amount is not None:
        user.investment_amount = answers.investment_amount

    db.commit()           # Save the updated user
    db.refresh(user)      # Reload from DB

    # Step 4: Return the risk profile response
    return RiskProfileResponse(
        user_id=user.id,
        risk_level=risk_result["risk_level"],
        risk_score=risk_result["risk_score"],
        description=risk_result["description"],
        investment_amount=user.investment_amount,
    )


# ============================================================
# GET /api/users/{user_id}/risk-profile — Get current risk profile
# ============================================================
@router.get(
    "/{user_id}/risk-profile",
    response_model=RiskProfileResponse,
    summary="Get user's risk profile",
)
def get_risk_profile(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieve the current risk profile for a user.

    Returns 404 if the user hasn't completed the questionnaire
    or set their risk tolerance yet.
    """

    # Find the user
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Check if risk profile has been computed
    if not user.risk_level:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Risk profile not yet set. "
                   "Use POST /api/users/{user_id}/risk-tolerance (simple) "
                   "or POST /api/users/{user_id}/risk-profile (questionnaire).",
        )

    # Get the description for this risk level
    description = get_risk_description(user.risk_level)

    # Return the existing risk profile
    return RiskProfileResponse(
        user_id=user.id,
        risk_level=user.risk_level,
        risk_score=user.risk_score,
        description=description,
        investment_amount=user.investment_amount,
    )
