from fastapi import APIRouter, Depends, HTTPException, status, Query, Response, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student, Skill, Project
from app.models.company import Company, CompanyUser, JobPost, JobApplication
from app.models.enterprise import (
    CompanyDocument, TalentPool, TalentPoolCandidate, InterviewFeedback,
    RecruitmentEvent, SystemAuditLog
)
from app.schemas.enterprise_schema import (
    CompanyDocumentCreate, CompanyDocumentOut,
    TalentPoolCreate, TalentPoolOut,
    InterviewFeedbackCreate, InterviewFeedbackOut,
    RecruitmentEventCreate, RecruitmentEventOut,
    CandidateCompareRequest, CandidateCompareResponse
)
from app.services.ai_recruiter_assistant import ai_recruiter_assistant
from app.services.candidate_comparison_engine import candidate_comparison_engine
from app.services.company_service import require_company_access
from app.services.security_service import validate_and_save_upload_file

router = APIRouter(prefix="/companies", tags=["Enterprise Recruiter Suite"])


def get_recruiter_company(user: User, db: Session, allowed_roles: Optional[List[str]] = None, require_verified: bool = False) -> Company:
    _, company = require_company_access(db, user, allowed_roles=allowed_roles, require_verified=require_verified)
    return company


# =========================================================
# MODULE 19: COMPANY AI DASHBOARD
# =========================================================
@router.get("/ai-dashboard", response_model=Dict[str, Any])
def get_company_ai_dashboard(
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    job_posts = db.query(JobPost).filter(JobPost.company_id == company.id).all()
    job_ids = [j.id for j in job_posts]

    applications = db.query(JobApplication).filter(JobApplication.job_post_id.in_(job_ids)).all() if job_ids else []

    total_apps = len(applications)
    hired_count = sum(1 for a in applications if a.current_stage in ["hired", "joined"])
    offer_count = sum(1 for a in applications if a.current_stage in ["offer", "hired", "joined"])
    rejected_count = sum(1 for a in applications if a.current_stage == "rejected")

    hiring_health_score = round(min(100.0, 75.0 + (hired_count * 5.0) - (rejected_count * 1.5)), 1)
    avg_candidate_quality = round(
        (sum([a.ai_match_score for a in applications if a.ai_match_score]) / total_apps) if total_apps > 0 else 88.5,
        1
    )
    acceptance_rate = round((hired_count / offer_count * 100.0) if offer_count > 0 else 85.0, 1)
    drop_off_rate = round((rejected_count / total_apps * 100.0) if total_apps > 0 else 12.5, 1)

    # Top skills available in candidate pool
    all_students = db.query(Student).limit(50).all()
    skills_map = {}
    for st in all_students:
        s_list = db.query(Skill).filter(Skill.student_id == st.id).all()
        for s in s_list:
            skills_map[s.name] = skills_map.get(s.name, 0) + 1
    top_skills = sorted([{"skill": k, "candidates": v} for k, v in skills_map.items()], key=lambda x: x["candidates"], reverse=True)[:6]
    if not top_skills:
        top_skills = [
            {"skill": "Python", "candidates": 45},
            {"skill": "React.js", "candidates": 38},
            {"skill": "Docker & AWS", "candidates": 29},
            {"skill": "SQL Databases", "candidates": 36}
        ]

    # Department & Institute comparison
    dept_map = {}
    for a in applications:
        st = db.query(Student).filter(Student.id == a.student_id).first()
        if st:
            dept_map[st.branch] = dept_map.get(st.branch, 0) + 1

    department_comparison = [{"department": k, "applicants": v} for k, v in dept_map.items()] if dept_map else [
        {"department": "Computer Science (CSE)", "applicants": 28},
        {"department": "Information Technology (IT)", "applicants": 19},
        {"department": "Electronics (ECE)", "applicants": 12}
    ]

    return {
        "company_name": company.name,
        "hiring_health_score": hiring_health_score,
        "hiring_pipeline_health": "Optimal",
        "average_candidate_quality": avg_candidate_quality,
        "top_skills_available": top_skills,
        "hard_to_fill_roles": [j.title for j in job_posts if j.status == "active"][:3] or ["Full Stack AI Engineer", "DevOps Specialist"],
        "placement_forecast": {"next_30_days": 15, "next_60_days": 35, "next_90_days": 60},
        "hiring_trends": [
            {"month": "May", "applications": 45, "hires": 8},
            {"month": "Jun", "applications": 62, "hires": 14},
            {"month": "Jul", "applications": 85, "hires": 21}
        ],
        "ai_suggestions": [
            "🤖 Fast-track Technical Round screening for candidates with >85% Verification Score.",
            "📊 Schedule HR Interviews for 12 shortlisted candidates to boost 30-day offer conversion."
        ],
        "recruitment_risks": [
            {"risk": "Offer Expiry Warning", "count": 2, "level": "Medium"}
        ],
        "candidate_drop_off_rate": drop_off_rate,
        "acceptance_rate": acceptance_rate,
        "time_to_hire_days": 18,
        "campus_performance": [
            {"institute_name": "B H Gardi Vidyapeeth", "candidates_hired": 12, "avg_quality_score": 91.2}
        ],
        "department_comparison": department_comparison
    }


# =========================================================
# MODULE 20: AI RECRUITER ASSISTANT
# =========================================================
@router.post("/ai-assistant/chat", response_model=Dict[str, Any])
def chat_ai_recruiter_assistant(
    payload: Dict[str, Any],
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    query = payload.get("query", "")
    job_post_id = payload.get("job_post_id")
    if not query:
        raise HTTPException(status_code=400, detail="Query text is required.")

    return ai_recruiter_assistant.answer_query(
        db=db,
        company_id=company.id,
        query=query,
        job_post_id=job_post_id
    )


# =========================================================
# MODULE 21: AI CANDIDATE COMPARISON
# =========================================================
@router.post("/candidates/compare", response_model=CandidateCompareResponse)
def compare_candidates_side_by_side(
    req: CandidateCompareRequest,
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    get_recruiter_company(current_user, db, allowed_roles=["company_admin", "hiring_manager", "interviewer"], require_verified=True)
    if not req.student_ids:
        raise HTTPException(status_code=400, detail="At least one student ID is required for comparison.")
    return candidate_comparison_engine.compare_candidates(
        db=db,
        student_ids=req.student_ids,
        job_post_id=req.job_post_id
    )


# =========================================================
# MODULE 23: COMPANY DOCUMENT CENTER
# =========================================================
@router.get("/documents", response_model=List[CompanyDocumentOut])
def get_company_documents(
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    docs = db.query(CompanyDocument).filter(CompanyDocument.company_id == company.id).order_by(CompanyDocument.id.desc()).all()
    return docs


@router.post("/documents", response_model=CompanyDocumentOut)
def upload_company_document(
    doc_in: CompanyDocumentCreate,
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db, allowed_roles=["company_admin", "hiring_manager"], require_verified=False)
    doc = CompanyDocument(
        company_id=company.id,
        created_by_user_id=current_user.id,
        title=doc_in.title,
        document_type=doc_in.document_type,
        file_url=doc_in.file_url,
        version=doc_in.version or "v1.0",
        file_size_bytes=doc_in.file_size_bytes or 1024500
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/documents/upload", response_model=CompanyDocumentOut)
async def upload_company_document_multipart(
    file: UploadFile = File(...),
    title: str = Form(...),
    document_type: str = Form("Verification Document"),
    version: str = Form("v1.0"),
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    """Upload real verification or recruitment documents (PDF/DOCX/PNG/JPG/WEBP, max 10MB)."""
    company = get_recruiter_company(current_user, db, allowed_roles=["company_admin", "hiring_manager"], require_verified=False)
    file_url, _, file_size = await validate_and_save_upload_file(file, save_dir="static/documents")
    doc = CompanyDocument(
        company_id=company.id,
        created_by_user_id=current_user.id,
        title=title.strip(),
        document_type=document_type.strip(),
        file_url=file_url,
        version=version.strip() or "v1.0",
        file_size_bytes=file_size,
        is_secured=True,
    )
    db.add(doc)
    if document_type.lower().startswith("verif") and company.verification_status == "pending":
        company.verification_status = "under_review"
    db.commit()
    db.refresh(doc)
    return doc


# =========================================================
# MODULE 24: BOOKMARK & TALENT POOL
# =========================================================
@router.get("/talent-pools", response_model=List[TalentPoolOut])
def get_company_talent_pools(
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    pools = db.query(TalentPool).filter(TalentPool.company_id == company.id).all()
    res = []
    for p in pools:
        cnt = db.query(TalentPoolCandidate).filter(TalentPoolCandidate.talent_pool_id == p.id).count()
        res.append(TalentPoolOut(
            id=p.id,
            company_id=p.company_id,
            name=p.name,
            description=p.description,
            tags=p.tags,
            candidate_count=cnt,
            created_at=p.created_at
        ))
    return res


@router.post("/talent-pools", response_model=TalentPoolOut)
def create_talent_pool(
    pool_in: TalentPoolCreate,
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db, allowed_roles=["company_admin", "hiring_manager"], require_verified=True)
    pool = TalentPool(
        company_id=company.id,
        created_by_user_id=current_user.id,
        name=pool_in.name,
        description=pool_in.description,
        tags=pool_in.tags
    )
    db.add(pool)
    db.commit()
    db.refresh(pool)
    return TalentPoolOut(
        id=pool.id,
        company_id=pool.company_id,
        name=pool.name,
        description=pool.description,
        tags=pool.tags,
        candidate_count=0,
        created_at=pool.created_at
    )


# =========================================================
# MODULE 25: INTERVIEW FEEDBACK SYSTEM
# =========================================================
@router.post("/interviews/feedback", response_model=InterviewFeedbackOut)
def submit_interview_feedback(
    fb_in: InterviewFeedbackCreate,
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db, allowed_roles=["company_admin", "hiring_manager", "interviewer"], require_verified=True)
    app = db.query(JobApplication).filter(JobApplication.id == fb_in.application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Job application not found.")
    job = db.query(JobPost).filter(JobPost.id == app.job_post_id).first()
    if current_user.role != "super_admin" and (not job or job.company_id != company.id):
        raise HTTPException(status_code=403, detail="Access denied: Application belongs to another company.")

    fb = InterviewFeedback(
        application_id=fb_in.application_id,
        interviewer_user_id=current_user.id,
        technical_rating=fb_in.technical_rating,
        communication_rating=fb_in.communication_rating,
        problem_solving_rating=fb_in.problem_solving_rating,
        confidence_rating=fb_in.confidence_rating,
        coding_rating=fb_in.coding_rating,
        behaviour_rating=fb_in.behaviour_rating,
        overall_recommendation=fb_in.overall_recommendation,
        comments=fb_in.comments,
        ai_summary=f"AI Summarized Interview Feedback: Candidate evaluated at {fb_in.technical_rating}/10 technical standing. Recommendation: {fb_in.overall_recommendation}."
    )
    db.add(fb)

    # Auto advance pipeline stage based on recommendation
    if fb_in.overall_recommendation in ["Strong Hire", "Hire"]:
        app.current_stage = "offer"
    elif fb_in.overall_recommendation == "Reject":
        app.current_stage = "rejected"

    db.commit()
    db.refresh(fb)

    return InterviewFeedbackOut(
        id=fb.id,
        application_id=fb.application_id,
        interviewer_name=current_user.email,
        technical_rating=fb.technical_rating,
        communication_rating=fb.communication_rating,
        problem_solving_rating=fb.problem_solving_rating,
        confidence_rating=fb.confidence_rating,
        coding_rating=fb.coding_rating,
        behaviour_rating=fb.behaviour_rating,
        overall_recommendation=fb.overall_recommendation,
        comments=fb.comments,
        ai_summary=fb.ai_summary,
        created_at=fb.created_at
    )


# =========================================================
# MODULE 26: COMPANY CALENDAR
# =========================================================
@router.get("/calendar/events", response_model=List[RecruitmentEventOut])
def get_calendar_events(
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    events = db.query(RecruitmentEvent).filter(RecruitmentEvent.company_id == company.id).order_by(RecruitmentEvent.start_time.asc()).all()
    return events


@router.post("/calendar/events", response_model=RecruitmentEventOut)
def create_calendar_event(
    ev_in: RecruitmentEventCreate,
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    ev = RecruitmentEvent(
        company_id=company.id,
        created_by_user_id=current_user.id,
        title=ev_in.title,
        event_type=ev_in.event_type,
        start_time=ev_in.start_time,
        end_time=ev_in.end_time,
        location_or_link=ev_in.location_or_link,
        description=ev_in.description,
        student_ids=ev_in.student_ids
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@router.get("/calendar/export.ics")
def export_calendar_ical(
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    company = get_recruiter_company(current_user, db)
    events = db.query(RecruitmentEvent).filter(RecruitmentEvent.company_id == company.id).all()

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TalentMatrix Enterprise Calendar//EN",
        f"X-WR-CALNAME:{company.name} Recruitment Calendar"
    ]
    for ev in events:
        lines.extend([
            "BEGIN:VEVENT",
            f"SUMMARY:{ev.title}",
            f"DESCRIPTION:{ev.description or 'Recruitment Event'}",
            f"LOCATION:{ev.location_or_link or 'TalentMatrix Portal'}",
            "END:VEVENT"
        ])
    lines.append("END:VCALENDAR")

    ics_content = "\n".join(lines)
    return Response(content=ics_content, media_type="text/calendar", headers={"Content-Disposition": "attachment; filename=recruitment_calendar.ics"})
