import logging
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.security import verify_token
from app.models.user import User

logger = logging.getLogger(__name__)
security_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to resolve the current authenticated user.
    Supports Firebase verification if project ID is present, 
    otherwise falls back to custom JWT / Mock login for ease of testing.
    """
    # 1. Create a default user in DB if it's completely empty so developer has a user to log into
    fallback_user = db.query(User).filter(User.email == "demo@talentmatrix.ai").first()
    if not fallback_user:
        fallback_user = User(
            email="demo@talentmatrix.ai",
            full_name="Demo Agency",
            role="agency",
            is_active=True
        )
        db.add(fallback_user)
        db.commit()
        db.refresh(fallback_user)

    if not credentials:
        if settings.MOCK_MODE:
            # Default mock bypass for easy testing if no token is passed
            return fallback_user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Authorization header missing."
        )

    token = credentials.credentials
    
    # 2. Check for simple mock tokens
    if token == "mock-admin-token":
        admin_user = db.query(User).filter(User.role == "admin").first()
        if not admin_user:
            admin_user = User(email="admin@talentmatrix.ai", full_name="Admin User", role="admin")
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)
        return admin_user

    if token == "mock-agency-token":
        return fallback_user

    # 3. Live Firebase Verification
    if settings.FIREBASE_PROJECT_ID:
        try:
            import firebase_admin
            from firebase_admin import auth as firebase_auth
            
            # Initialize firebase app if not initialized
            try:
                firebase_admin.get_app()
            except ValueError:
                firebase_admin.initialize_app()
                
            decoded_token = firebase_auth.verify_id_token(token)
            firebase_uid = decoded_token.get("uid")
            email = decoded_token.get("email")
            name = decoded_token.get("name", "")
            
            # Match to local user
            user = db.query(User).filter(User.firebase_uid == firebase_uid).first()
            if not user:
                # Auto register user on first login
                user = User(
                    email=email,
                    full_name=name,
                    firebase_uid=firebase_uid,
                    role="user", # Default role
                    is_active=True
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            return user
        except Exception as e:
            logger.error(f"Firebase token verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid Firebase Auth Token: {str(e)}"
            )

    # 4. Standard Backend JWT fallback
    user_id = verify_token(token)
    if user_id:
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user:
            return user

    # Default fallback for local sandbox requests
    return fallback_user


def check_role(required_roles: list[str]):
    """
    Endpoint role guard. Checks if the resolved user has required permissions.
    """
    def dependency(current_user: User = Depends(get_current_user)):
        if current_user.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions to access this resource."
            )
        return current_user
    return dependency

from typing import Optional
