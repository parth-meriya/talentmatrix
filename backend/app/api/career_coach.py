from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.learning import CareerInsight, AIRecommendation
from app.schemas.learning_schema import CareerInsightOut, AIRecommendationOut, AIChatRequest, AIChatResponse
from app.services.career_coach_service import analyze_student_profile, ask_career_coach
from typing import List, Dict, Any

router = APIRouter(prefix="/coach", tags=["AI Career Coach"])


@router.get("/dashboard", response_model=Dict[str, Any])
def get_coach_dashboard(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns AI Career Coach summary metrics, diagnostic insights, and recommendations.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    insight = db.query(CareerInsight).filter(CareerInsight.student_id == student.id).first()
    if not insight:
        insight = analyze_student_profile(db, student.id)

    recommendations = db.query(AIRecommendation).filter(
        AIRecommendation.student_id == student.id,
        AIRecommendation.is_completed == False
    ).order_by(AIRecommendation.id.desc()).all()

    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "enrollment_number": student.enrollment_number,
        "career_summary": insight.career_summary,
        "readiness_score": insight.career_readiness_score,
        "readiness_badge": insight.readiness_badge,
        "placement_eligibility_count": insight.placement_eligibility_count,
        "strengths": insight.strengths or [],
        "weaknesses": insight.weaknesses or [],
        "skill_gaps": insight.skill_gaps or [],
        "ats_issues": insight.ats_issues or [],
        "missing_projects": insight.missing_projects or [],
        "missing_certifications": insight.missing_certifications or [],
        "recommendations": [{
            "id": r.id,
            "category": r.category,
            "title": r.title,
            "description": r.description,
            "priority": r.priority,
            "action_url": r.action_url,
            "reason": r.reason
        } for r in recommendations]
    }


@router.post("/chat", response_model=AIChatResponse)
def ask_coach_chat(
    req: AIChatRequest,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    RAG Grounded AI Chat Assistant answering career queries strictly using database records.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    res = ask_career_coach(db, student.id, req.query)
    return AIChatResponse(
        query=res["query"],
        answer=res["answer"],
        grounded_context=res["grounded_context"],
        suggested_actions=res["suggested_actions"]
    )
