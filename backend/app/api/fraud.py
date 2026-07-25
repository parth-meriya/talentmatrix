from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional

from app.core.database import get_db
from app.auth.auth_bearer import RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.enterprise import FraudRiskLog
from app.schemas.enterprise_schema import FraudRiskLogOut
from app.services.fraud_detection_engine import fraud_detection_engine

router = APIRouter(prefix="/admin/fraud-detection", tags=["AI Fraud Detection"])


@router.get("/logs", response_model=List[FraudRiskLogOut])
def get_fraud_risk_logs(
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    logs = db.query(FraudRiskLog).order_by(FraudRiskLog.risk_score.desc()).all()
    res = []
    for l in logs:
        st = db.query(Student).filter(Student.id == l.student_id).first()
        res.append(FraudRiskLogOut(
            id=l.id,
            student_id=l.student_id,
            student_name=st.full_name if st else "Candidate Student",
            enrollment_number=st.enrollment_number if st else "",
            risk_score=l.risk_score,
            risk_level=l.risk_level,
            flagged_reasons=l.flagged_reasons,
            details=l.details,
            is_resolved=l.is_resolved,
            resolution_notes=l.resolution_notes,
            created_at=l.created_at
        ))
    return res


@router.post("/scan/{student_id}", response_model=FraudRiskLogOut)
def trigger_fraud_scan_for_student(
    student_id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    log = fraud_detection_engine.scan_student_profile(db, student_id)
    st = db.query(Student).filter(Student.id == log.student_id).first()
    return FraudRiskLogOut(
        id=log.id,
        student_id=log.student_id,
        student_name=st.full_name if st else "Candidate Student",
        enrollment_number=st.enrollment_number if st else "",
        risk_score=log.risk_score,
        risk_level=log.risk_level,
        flagged_reasons=log.flagged_reasons,
        details=log.details,
        is_resolved=log.is_resolved,
        resolution_notes=log.resolution_notes,
        created_at=log.created_at
    )


@router.put("/resolve/{log_id}", response_model=Dict[str, Any])
def resolve_fraud_flag(
    log_id: int,
    payload: Dict[str, Any],
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    log = db.query(FraudRiskLog).filter(FraudRiskLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Fraud log entry not found.")

    log.is_resolved = True
    log.resolution_notes = payload.get("resolution_notes", "Resolved by Admin")
    log.risk_level = "Low"
    log.risk_score = 5.0
    db.commit()

    return {"status": "success", "message": f"Fraud risk log #{log_id} resolved cleanly."}
