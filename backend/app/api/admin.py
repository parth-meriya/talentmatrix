from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.auth.security import hash_password
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.log import AuditLog
from app.schemas.institute import InstituteCreate, InstituteOut
from typing import List, Dict, Any

router = APIRouter(prefix="/admin", tags=["Super Admin Module"])

@router.post("/institutes", response_model=InstituteOut)
def create_new_institute(
    req: InstituteCreate,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Creates a new educational institute and registers its primary administrator.
    """
    if req.domain:
        exists = db.query(Institute).filter(Institute.domain == req.domain).first()
        if exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Institute domain is already registered."
            )
        
    admin_exists = db.query(User).filter(User.email == req.admin_email).first()
    if admin_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator email is already associated with another account."
        )
        
    # Create Institute profile
    inst = Institute(
        name=req.name,
        domain=req.domain,
        address=req.address
    )
    db.add(inst)
    db.flush()
    
    # Create Admin User credentials
    admin_user = User(
        email=req.admin_email,
        password_hash=hash_password(req.admin_password),
        role="institute_admin"
    )
    db.add(admin_user)
    db.flush()
    
    # Create Admin Profile Details
    admin_profile = InstituteAdmin(
        user_id=admin_user.id,
        institute_id=inst.id,
        full_name=req.admin_name
    )
    db.add(admin_profile)
    
    # Record Platform Audit Log
    log = AuditLog(
        user_id=current_user.id,
        action="create_institute",
        entity_name="institutes",
        entity_id=inst.id,
        details=f"Created new institute entity: {req.name}"
    )
    db.add(log)
    
    db.commit()
    db.refresh(inst)
    return inst

@router.get("/institutes", response_model=List[InstituteOut])
def get_all_institutes(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Renders list of all registered colleges and campuses.
    """
    return db.query(Institute).all()

@router.get("/logs")
def get_system_logs(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Lists system audit logs for administrative platform reviews.
    """
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100).all()
    return [{
        "id": l.id,
        "action": l.action,
        "details": l.details,
        "timestamp": l.timestamp.isoformat() if l.timestamp else None
    } for l in logs]
