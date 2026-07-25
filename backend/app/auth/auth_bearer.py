from fastapi import Request, HTTPException, Security, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth.jwt_handler import decode_token
from app.database.connection import get_db
from app.models.user import User
from app.models.security import UserLoginSession
from sqlalchemy.orm import Session
from typing import List

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security), 
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency injection fetching the current authenticated user via JWT.
    Validates token signature, account status, and session revocation.
    """
    token = credentials.credentials
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    email = payload.get("sub")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload missing user identifier.",
        )
        
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found in system database.",
        )
        
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    # Verify session is active & not revoked (if session tracking is active)
    active_session = db.query(UserLoginSession).filter(
        UserLoginSession.user_id == user.id,
        UserLoginSession.session_token == token,
        UserLoginSession.is_active == False
    ).first()

    if active_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked or logged out from another device.",
        )
        
    return user

class RoleChecker:
    """
    FastAPI dependency gating routes based on user role memberships.
    Roles supported: student, institute_admin, recruiter, recruiter_manager, company_hr, super_admin.
    """
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        # Super admin has global platform override access
        if current_user.role == "super_admin":
            return current_user

        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required role in: {self.allowed_roles}",
            )
        return current_user
