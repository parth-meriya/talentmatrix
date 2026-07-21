from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.security import hash_password, verify_password
from app.auth.jwt_handler import create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.models.student import Student
from app.schemas.user import LoginRequest, TokenResponse, TokenRefreshRequest
from typing import Dict

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """
    JWT authentication.
    Supports flexible login by email or student enrollment number (case-insensitive & trimmed).
    """
    from sqlalchemy import func

    identifier = (req.enrollment_number or req.email or "").strip().lower()
    password = (req.password or "").strip()

    if not identifier or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide username/email/enrollment number and password."
        )

    user = None

    # 1. Try matching student enrollment number (case-insensitive)
    student = db.query(Student).filter(func.lower(Student.enrollment_number) == identifier).first()
    if student and student.user:
        user = student.user

    # 2. Try matching user email (case-insensitive) if not found by enrollment
    if not user:
        user = db.query(User).filter(func.lower(User.email) == identifier).first()

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect username/credentials or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    # Issue access and refresh tokens
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})

    # Persist refresh token session in database
    user.refresh_token = refresh_token
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "role": user.role,
        "user_id": user.id,
        "email": user.email
    }

@router.post("/refresh", response_model=TokenResponse)
def refresh_token(req: TokenRefreshRequest, db: Session = Depends(get_db)):
    """
    Unlocks a fresh access token using a valid refresh token.
    """
    payload = decode_token(req.refresh_token)
    if not payload or not payload.get("refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token."
        )

    email = payload.get("sub")
    user = db.query(User).filter(User.email == email, User.refresh_token == req.refresh_token).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token session revoked or expired."
        )

    # Issue fresh tokens
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})

    user.refresh_token = refresh_token
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "role": user.role,
        "user_id": user.id,
        "email": user.email
    }

@router.post("/logout")
def logout(email: str, db: Session = Depends(get_db)):
    """
    Clears the refresh token session from database storage.
    """
    user = db.query(User).filter(User.email == email).first()
    if user:
        user.refresh_token = None
        db.commit()
    return {"message": "Logged out successfully."}
