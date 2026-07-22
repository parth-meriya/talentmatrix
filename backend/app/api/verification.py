from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.workflow import VerificationScore, VerificationHistory
from app.services.verification_engine import calculate_verification_score

router = APIRouter(prefix="/verification", tags=["Candidate Verification Engine"])


@router.get("", response_model=Dict[str, Any])
def get_current_verification(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns current Candidate Verification Score breakdown, badge, readiness status, and improvement suggestions.
    """
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")
        student_id = student.id
    else:
        # Admin testing default
        student = db.query(Student).first()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No student record found.")
        student_id = student.id

    score = calculate_verification_score(db, student_id, reason_event="Dashboard Fetch")

    # Dynamic improvement suggestions
    suggestions = []
    if score.resume_quality_score < 80.0:
        suggestions.append("Upload an updated resume and request Institute Admin review for +15 score boost.")
    if score.profile_completion_score < 90.0:
        suggestions.append("Complete missing personal/academic profile fields (Address, LinkedIn, GitHub URLs).")
    if score.assessment_score < 75.0:
        suggestions.append("Attempt additional official practice assessments to increase your assessment metric.")
    if score.project_quality_score < 70.0:
        suggestions.append("Add verified technical projects to showcase your practical skills.")
    if not suggestions:
        suggestions.append("Your candidate verification profile is optimized for top campus placement drives!")

    return {
        "student_id": student_id,
        "overall_score": score.overall_score,
        "confidence_score": score.confidence_score,
        "badge": score.badge,
        "readiness_status": score.readiness_status,
        "breakdown": {
            "resume_quality": {"score": score.resume_quality_score, "weight": "25%"},
            "profile_completion": {"score": score.profile_completion_score, "weight": "20%"},
            "projects": {"score": score.project_quality_score, "weight": "20%"},
            "skills": {"score": score.skills_score, "weight": "15%"},
            "assessments": {"score": score.assessment_score, "weight": "20%"}
        },
        "improvement_suggestions": suggestions,
        "updated_at": score.updated_at.strftime("%Y-%m-%d %H:%M")
    }


@router.get("/history", response_model=List[Dict[str, Any]])
def get_verification_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns historical score timeline entries for candidate progress tracking.
    """
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student:
            return []
        student_id = student.id
    else:
        student = db.query(Student).first()
        if not student:
            return []
        student_id = student.id

    history_records = db.query(VerificationHistory).filter(
        VerificationHistory.student_id == student_id
    ).order_by(VerificationHistory.id.desc()).limit(20).all()

    result = []
    for h in history_records:
        result.append({
            "id": h.id,
            "overall_score": h.overall_score,
            "badge": h.badge,
            "reason_event": h.reason_event,
            "recorded_at": h.recorded_at.strftime("%Y-%m-%d %H:%M")
        })
    return result


@router.post("/recalculate", response_model=Dict[str, Any])
def force_recalculate_verification(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Forces instant recalculation of Candidate Verification Score.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    score = calculate_verification_score(db, student.id, reason_event="Manual User Recalculation")
    return {
        "message": "Candidate Verification Score recalculated successfully.",
        "overall_score": score.overall_score,
        "badge": score.badge
    }
