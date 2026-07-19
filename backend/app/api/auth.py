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
    Supports Student login (via enrollment_number) and Admins (via email).
    """
    user = None
    if req.enrollment_number:
        # Student Login: Query via student enrollment
        student = db.query(Student).filter(Student.enrollment_number == req.enrollment_number).first()
        if not student:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Student enrollment record not found."
            )
        user = student.user
    elif req.email:
        # Admin / Faculty Login: Query via email
        user = db.query(User).filter(User.email == req.email).first()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide email or enrollment number to authenticate."
        )

    if not user or not verify_password(req.password, user.password_hash):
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
