from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_handler import get_current_user
from app.models.user import User
from app.services.cache_service import cache_service

router = APIRouter(prefix="/admin/cache", tags=["Cache Management"])

@router.post("/purge")
def purge_cache(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Clears all cached records from the database table.
    """
    # Restrict to agency role or admin
    if current_user.role not in ["agency", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted to administrators."
        )

    cache_service.purge_all(db)
    return {"message": "Database cache purged successfully."}
