from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.auth.security import hash_password
from app.models.user import User
from app.models.company import Company, CompanyUser, JobPost, JobApplication, HiringPipelineStage, AICandidateMatch
from app.models.enterprise import SystemAuditLog
from app.models.student import Student
from app.models.resume import Resume
from app.models.log import AuditLog, Notification
from app.schemas.company_schema import (
    CompanyUpdateRequest, JobPostCreateRequest, JobPostUpdateRequest,
    ApplicationStageUpdateRequest, JobApplicationRequest,
    CompanyTeamMemberCreate, CompanyTeamMemberUpdate
)
from app.services.company_service import (
    get_recruiter_company, get_recruiter_dashboard,
    get_company_jobs, get_job_applicants, get_recruitment_analytics,
    require_company_access, get_effective_company_role, get_effective_verification_status,
    VALID_COMPANY_ROLES
)
from app.services.recruitment_ai_service import rank_candidates_for_job, auto_screen_applications
from app.services.security_service import validate_password_strength, validate_and_save_upload_file

router = APIRouter(prefix="/companies", tags=["Company & Recruiter Portal"])


# ==========================================
# Helper
# ==========================================

def _get_company_or_403(
    db: Session,
    user: User,
    allowed_roles: Optional[List[str]] = None,
    require_verified: bool = False
) -> Company:
    """Enforce active recruiter company access, optional team role, and verification state."""
    _, company = require_company_access(db, user, allowed_roles=allowed_roles, require_verified=require_verified)
    return company


# ==========================================
# 1. RECRUITER DASHBOARD
# ==========================================

@router.get("/dashboard")
def recruiter_dashboard(
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Get recruiter dashboard with aggregated hiring metrics."""
    return get_recruiter_dashboard(db, current_user.id)


# ==========================================
# 2. COMPANY PROFILE
# ==========================================

@router.get("/profile")
def get_company_profile(
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Get company profile, verification state, and recruiter team details."""
    company_user, company = require_company_access(db, current_user, require_verified=False)

    team_members = db.query(CompanyUser).filter(CompanyUser.company_id == company.id).all()
    team_list = []
    for member in team_members:
        u = db.query(User).filter(User.id == member.user_id).first()
        team_list.append({
            "id": member.id,
            "user_id": member.user_id,
            "email": u.email if u else "",
            "full_name": u.username or u.email if u else "",
            "company_role": get_effective_company_role(member),
            "designation": member.designation,
            "department": member.department,
            "is_primary_contact": member.is_primary_contact,
            "is_active": getattr(member, "is_active", True) is not False,
        })

    return {
        "id": company.id,
        "name": company.name,
        "logo_url": company.logo_url,
        "website": company.website,
        "industry": company.industry,
        "headquarters_city": company.headquarters_city,
        "headquarters_state": company.headquarters_state,
        "headquarters_country": company.headquarters_country,
        "description": company.description,
        "company_size": company.company_size,
        "founded_year": company.founded_year,
        "linkedin_url": company.linkedin_url,
        "contact_email": company.contact_email,
        "contact_phone": company.contact_phone,
        "is_verified": bool(company.is_verified),
        "verification_status": get_effective_verification_status(company),
        "verification_notes": company.verification_notes,
        "is_active": bool(company.is_active),
        "team_members": team_list,
        "current_user_designation": company_user.designation if company_user else None,
        "current_user_company_role": get_effective_company_role(company_user) if company_user else "company_admin",
    }


@router.put("/profile")
def update_company_profile(
    data: CompanyUpdateRequest,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Update company profile details (Company Admin only)."""
    company = _get_company_or_403(db, current_user, allowed_roles=["company_admin"], require_verified=False)

    update_fields = data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        if hasattr(company, field):
            setattr(company, field, value.strip() if isinstance(value, str) else value)

    db.add(SystemAuditLog(
        user_id=current_user.id,
        user_email=current_user.email,
        user_role=current_user.role,
        action="COMPANY_PROFILE_UPDATED",
        resource_type="Company",
        resource_id=company.id,
        new_value={"updated_fields": list(update_fields.keys())},
    ))
    db.commit()
    db.refresh(company)
    return {"message": "Company profile updated successfully", "company_id": company.id}


@router.post("/profile/logo")
async def upload_company_logo(
    file: UploadFile = File(...),
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Upload company logo image (PNG/JPG/WEBP, Company Admin only)."""
    company = _get_company_or_403(db, current_user, allowed_roles=["company_admin"], require_verified=False)
    file_url, _, size_bytes = await validate_and_save_upload_file(
        file, save_dir="static/logos", allowed_exts={".png", ".jpg", ".jpeg", ".webp"}
    )
    company.logo_url = file_url
    db.commit()
    return {"message": "Company logo uploaded successfully", "logo_url": file_url, "size_bytes": size_bytes}


# ==========================================
# 2B. RECRUITER TEAM MANAGEMENT (RBAC)
# ==========================================

@router.get("/team")
def list_company_team(
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """List all recruiter seats for the caller's company."""
    _, company = require_company_access(db, current_user, require_verified=False)
    members = db.query(CompanyUser).filter(CompanyUser.company_id == company.id).order_by(CompanyUser.id.asc()).all()
    out = []
    for m in members:
        u = db.query(User).filter(User.id == m.user_id).first()
        out.append({
            "id": m.id,
            "user_id": m.user_id,
            "full_name": u.username or u.email if u else "",
            "email": u.email if u else "",
            "company_role": get_effective_company_role(m),
            "designation": m.designation,
            "department": m.department,
            "is_primary_contact": m.is_primary_contact,
            "is_active": getattr(m, "is_active", True) is not False,
            "joined_at": m.joined_at.isoformat() if m.joined_at else None,
        })
    return {"company_id": company.id, "company_name": company.name, "members": out}


@router.post("/team")
def add_company_team_member(
    req: CompanyTeamMemberCreate,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Company Admin invites/adds a Hiring Manager, Interviewer, or Co-Admin to their company."""
    from sqlalchemy import func
    _, company = require_company_access(db, current_user, allowed_roles=["company_admin"], require_verified=False)

    role_clean = (req.company_role or "interviewer").strip().lower()
    if role_clean not in VALID_COMPANY_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid company_role '{role_clean}'. Allowed: {sorted(VALID_COMPANY_ROLES)}")

    email_clean = req.email.strip().lower()
    if db.query(User).filter(func.lower(User.email) == email_clean).first():
        raise HTTPException(status_code=400, detail=f"Email '{email_clean}' is already registered.")

    validate_password_strength(req.password)

    new_user = User(
        email=email_clean,
        username=req.full_name.strip(),
        password_hash=hash_password(req.password),
        role="recruiter",
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    member = CompanyUser(
        user_id=new_user.id,
        company_id=company.id,
        company_role=role_clean,
        designation=(req.designation or role_clean.replace("_", " ").title()).strip(),
        department=(req.department or "").strip() or None,
        is_primary_contact=False,
        is_active=True,
    )
    db.add(member)
    db.add(SystemAuditLog(
        user_id=current_user.id,
        user_email=current_user.email,
        user_role=current_user.role,
        action="COMPANY_TEAM_MEMBER_ADDED",
        resource_type="CompanyUser",
        resource_id=new_user.id,
        new_value={"email": email_clean, "company_role": role_clean, "company_id": company.id},
    ))
    db.commit()
    db.refresh(member)

    return {
        "id": member.id,
        "user_id": new_user.id,
        "full_name": new_user.username,
        "email": new_user.email,
        "company_role": member.company_role,
        "designation": member.designation,
        "department": member.department,
        "is_active": member.is_active,
    }


@router.patch("/team/{member_id}")
def update_company_team_member(
    member_id: int,
    req: CompanyTeamMemberUpdate,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Company Admin updates team member role, designation, department, or active state."""
    _, company = require_company_access(db, current_user, allowed_roles=["company_admin"], require_verified=False)

    member = db.query(CompanyUser).filter(CompanyUser.id == member_id, CompanyUser.company_id == company.id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found in your company.")

    if member.user_id == current_user.id and (
        (req.is_active is False) or (req.company_role and req.company_role.strip().lower() != "company_admin")
    ):
        raise HTTPException(status_code=400, detail="Cannot deactivate or demote your own primary company_admin account.")

    if req.company_role is not None:
        r_clean = req.company_role.strip().lower()
        if r_clean not in VALID_COMPANY_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid company_role '{r_clean}'.")
        member.company_role = r_clean
    if req.designation is not None:
        member.designation = req.designation.strip()
    if req.department is not None:
        member.department = req.department.strip()
    if req.is_active is not None:
        member.is_active = req.is_active
        u = db.query(User).filter(User.id == member.user_id).first()
        if u:
            u.is_active = req.is_active

    db.commit()
    return {
        "message": "Team member updated successfully",
        "id": member.id,
        "company_role": get_effective_company_role(member),
        "is_active": member.is_active,
    }


@router.delete("/team/{member_id}")
def deactivate_company_team_member(
    member_id: int,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Company Admin deactivates a team member from their company."""
    _, company = require_company_access(db, current_user, allowed_roles=["company_admin"], require_verified=False)
    member = db.query(CompanyUser).filter(CompanyUser.id == member_id, CompanyUser.company_id == company.id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found in your company.")
    if member.user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot remove your own admin seat.")
    member.is_active = False
    u = db.query(User).filter(User.id == member.user_id).first()
    if u:
        u.is_active = False
    db.commit()
    return {"message": "Team member deactivated successfully", "id": member.id}


# ==========================================
# 3. JOB POST CRUD
# ==========================================

@router.post("/jobs")
def create_job_post(
    data: JobPostCreateRequest,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Create a new job post (Verified Company Admin or Hiring Manager only)."""
    company = _get_company_or_403(db, current_user, allowed_roles=["company_admin", "hiring_manager"], require_verified=True)
    
    deadline = None
    if data.application_deadline:
        try:
            deadline = datetime.fromisoformat(data.application_deadline)
        except ValueError:
            pass
    
    job = JobPost(
        company_id=company.id,
        created_by_user_id=current_user.id,
        title=data.title,
        description=data.description,
        role_type=data.role_type or "Full-Time",
        department=data.department,
        location=data.location,
        is_remote=data.is_remote or False,
        salary_min=data.salary_min,
        salary_max=data.salary_max,
        currency=data.currency or "INR",
        stipend_amount=data.stipend_amount,
        skills_required=data.skills_required,
        min_cgpa=data.min_cgpa or 0.0,
        min_experience_years=data.min_experience_years or 0,
        eligible_branches=data.eligible_branches,
        eligible_passing_years=data.eligible_passing_years,
        application_deadline=deadline,
        status=(data.status or "published").lower(),
        is_featured=data.is_featured or False,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    return {"message": "Job post created successfully", "job_id": job.id}


@router.get("/jobs")
def list_company_jobs(
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """List all job posts for the recruiter's company."""
    company = _get_company_or_403(db, current_user)
    return get_company_jobs(db, company.id)


@router.get("/jobs/{job_id}")
def get_job_post_detail(
    job_id: int,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Get detailed job post info including description and applicant summary."""
    company = _get_company_or_403(db, current_user)
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.company_id == company.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job post not found")
    
    # Increment view count
    job.views_count = (job.views_count or 0) + 1
    db.commit()
    
    from sqlalchemy import func
    applicant_count = db.query(func.count(JobApplication.id)).filter(
        JobApplication.job_post_id == job_id).scalar() or 0
    
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "role_type": job.role_type,
        "department": job.department,
        "location": job.location,
        "is_remote": job.is_remote,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "currency": job.currency,
        "stipend_amount": job.stipend_amount,
        "skills_required": job.skills_required or [],
        "min_cgpa": job.min_cgpa,
        "min_experience_years": job.min_experience_years,
        "eligible_branches": job.eligible_branches or [],
        "eligible_passing_years": job.eligible_passing_years or [],
        "application_deadline": job.application_deadline.isoformat() if job.application_deadline else None,
        "status": job.status,
        "is_featured": job.is_featured,
        "views_count": job.views_count,
        "applicant_count": applicant_count,
        "company_name": company.name,
        "company_logo_url": company.logo_url,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }


@router.put("/jobs/{job_id}")
def update_job_post(
    job_id: int,
    data: JobPostUpdateRequest,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Update a job post."""
    company = _get_company_or_403(db, current_user, allowed_roles=["company_admin", "hiring_manager"], require_verified=True)
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.company_id == company.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job post not found")
    
    update_fields = data.model_dump(exclude_unset=True)
    
    # Handle deadline separately
    if "application_deadline" in update_fields and update_fields["application_deadline"]:
        try:
            update_fields["application_deadline"] = datetime.fromisoformat(update_fields["application_deadline"])
        except ValueError:
            del update_fields["application_deadline"]
    
    for field, value in update_fields.items():
        if hasattr(job, field):
            setattr(job, field, value)
    
    db.commit()
    return {"message": "Job post updated successfully", "job_id": job.id}


@router.delete("/jobs/{job_id}")
def delete_job_post(
    job_id: int,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Delete/archive a job post."""
    company = _get_company_or_403(db, current_user, allowed_roles=["company_admin", "hiring_manager"], require_verified=True)
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.company_id == company.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job post not found")
    
    # Archive instead of hard delete if it has applications
    from sqlalchemy import func
    app_count = db.query(func.count(JobApplication.id)).filter(
        JobApplication.job_post_id == job_id).scalar() or 0
    
    if app_count > 0:
        job.status = "closed"
        db.commit()
        return {"message": "Job post archived (has existing applications)", "job_id": job.id}
    else:
        db.delete(job)
        db.commit()
        return {"message": "Job post deleted successfully", "job_id": job_id}


# ==========================================
# 4. APPLICANT MANAGEMENT
# ==========================================

@router.get("/jobs/{job_id}/applicants")
def list_job_applicants(
    job_id: int,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """List all applicants for a job post with AI match scores."""
    company = _get_company_or_403(db, current_user)
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.company_id == company.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job post not found")
    
    return get_job_applicants(db, job_id)


@router.post("/jobs/{job_id}/ai-rank")
def trigger_ai_ranking(
    job_id: int,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Trigger AI candidate ranking for a job post."""
    company = _get_company_or_403(db, current_user, allowed_roles=["company_admin", "hiring_manager"], require_verified=True)
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.company_id == company.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job post not found")
    
    results = rank_candidates_for_job(db, job_id)
    return {
        "message": f"AI ranking completed for {len(results)} candidates",
        "job_id": job_id,
        "ranked_candidates": results
    }


@router.patch("/applications/{application_id}/stage")
def update_application_stage(
    application_id: int,
    data: ApplicationStageUpdateRequest,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Update an application's hiring pipeline stage."""
    allowed = ["company_admin", "hiring_manager"] if data.stage in {"offer", "hired", "rejected"} else ["company_admin", "hiring_manager", "interviewer"]
    company = _get_company_or_403(db, current_user, allowed_roles=allowed, require_verified=True)
    
    application = db.query(JobApplication).filter(JobApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Verify this application belongs to recruiter's company
    job = db.query(JobPost).filter(
        JobPost.id == application.job_post_id, 
        JobPost.company_id == company.id
    ).first()
    if not job:
        raise HTTPException(status_code=403, detail="Application does not belong to your company")
    
    # Stage ordering
    stage_order_map = {
        "applied": 0, "screening": 1, "shortlisted": 2, "interview": 3,
        "technical_test": 4, "hr_round": 5, "offer": 6, "hired": 7, "rejected": -1
    }
    
    new_stage = data.stage
    if new_stage not in stage_order_map:
        raise HTTPException(status_code=400, detail=f"Invalid stage: {new_stage}")
    
    # Update current stage
    old_stage = application.current_stage
    application.current_stage = new_stage
    application.updated_at = datetime.now(timezone.utc)
    
    if new_stage == "rejected" and data.rejection_reason:
        application.rejection_reason = data.rejection_reason
    if data.feedback:
        application.recruiter_notes = data.feedback
    
    # Create pipeline stage record
    scheduled_at = None
    if data.scheduled_at:
        try:
            scheduled_at = datetime.fromisoformat(data.scheduled_at)
        except ValueError:
            pass
    
    pipeline_stage = HiringPipelineStage(
        application_id=application.id,
        stage_name=new_stage,
        stage_order=stage_order_map.get(new_stage, 0),
        status="passed" if new_stage != "rejected" else "failed",
        reviewer_user_id=current_user.id,
        feedback=data.feedback,
        score=data.score,
        scheduled_at=scheduled_at,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(pipeline_stage)
    
    # Send notification to student
    student = db.query(Student).filter(Student.id == application.student_id).first()
    if student:
        stage_messages = {
            "screening": f"Your application for '{job.title}' at {company.name} is under screening.",
            "shortlisted": f"🎉 You've been shortlisted for '{job.title}' at {company.name}!",
            "interview": f"📅 Interview scheduled for '{job.title}' at {company.name}.",
            "technical_test": f"📝 Technical test scheduled for '{job.title}' at {company.name}.",
            "hr_round": f"🤝 HR round scheduled for '{job.title}' at {company.name}.",
            "offer": f"🎊 Offer received for '{job.title}' at {company.name}!",
            "hired": f"✅ Congratulations! You're hired for '{job.title}' at {company.name}!",
            "rejected": f"Your application for '{job.title}' at {company.name} was not selected.",
        }
        msg = stage_messages.get(new_stage, f"Application status updated to {new_stage}")
        try:
            notif = Notification(
                user_id=student.user_id,
                title=f"Application Update: {job.title}",
                message=msg
            )
            db.add(notif)
        except Exception:
            pass
    
    db.commit()
    
    return {
        "message": f"Application stage updated: {old_stage} → {new_stage}",
        "application_id": application.id,
        "new_stage": new_stage,
    }


# ==========================================
# 5. RECRUITMENT ANALYTICS
# ==========================================

@router.get("/analytics")
def recruitment_analytics(
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Get detailed recruitment analytics for the company."""
    company = _get_company_or_403(db, current_user)
    return get_recruitment_analytics(db, company.id)


# ==========================================
# 6. PUBLIC JOB BROWSING (Students)
# ==========================================

@router.get("/public/jobs")
def browse_public_jobs(
    role_type: Optional[str] = None,
    location: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Browse active/published job posts (student-facing)."""
    query = db.query(JobPost).filter(JobPost.status.in_(["active", "published"]))
    
    if role_type:
        query = query.filter(JobPost.role_type == role_type)
    if location:
        query = query.filter(JobPost.location.ilike(f"%{location}%"))
    
    jobs = query.order_by(JobPost.is_featured.desc(), JobPost.created_at.desc()).all()
    
    result = []
    for job in jobs:
        company = db.query(Company).filter(Company.id == job.company_id).first()
        
        # Check if current student already applied
        already_applied = False
        if current_user.role == "student":
            student = db.query(Student).filter(Student.user_id == current_user.id).first()
            if student:
                existing = db.query(JobApplication).filter(
                    JobApplication.job_post_id == job.id,
                    JobApplication.student_id == student.id
                ).first()
                already_applied = existing is not None
        
        result.append({
            "id": job.id,
            "title": job.title,
            "description": (job.description or "")[:300],
            "role_type": job.role_type,
            "department": job.department,
            "location": job.location,
            "is_remote": job.is_remote,
            "salary_min": job.salary_min,
            "salary_max": job.salary_max,
            "currency": job.currency,
            "stipend_amount": job.stipend_amount,
            "skills_required": job.skills_required or [],
            "min_cgpa": job.min_cgpa,
            "eligible_branches": job.eligible_branches or [],
            "application_deadline": job.application_deadline.isoformat() if job.application_deadline else None,
            "is_featured": job.is_featured,
            "company_name": company.name if company else "Unknown",
            "company_logo_url": company.logo_url if company else None,
            "company_industry": company.industry if company else None,
            "already_applied": already_applied,
            "created_at": job.created_at.isoformat() if job.created_at else None,
        })
    
    return result


@router.post("/public/jobs/{job_id}/apply")
def apply_to_job(
    job_id: int,
    data: JobApplicationRequest = None,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """Student applies to a job post."""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")
    
    # Check if student has an approved profile
    if student.profile_status != "approved":
        raise HTTPException(status_code=400, detail="Your profile must be approved before applying to jobs")
    
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.status.in_(["active", "published"])).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job post not found or is no longer active")
    
    # Check for duplicate application
    existing = db.query(JobApplication).filter(
        JobApplication.job_post_id == job_id,
        JobApplication.student_id == student.id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You have already applied to this job")
    
    # Check CGPA eligibility
    if job.min_cgpa and student.current_cgpa and student.current_cgpa < job.min_cgpa:
        raise HTTPException(
            status_code=400, 
            detail=f"Minimum CGPA requirement is {job.min_cgpa}. Your CGPA: {student.current_cgpa}"
        )
    
    # Get resume
    resume_id = None
    if data and data.resume_id:
        resume_id = data.resume_id
    else:
        latest_resume = db.query(Resume).filter(
            Resume.student_id == student.id
        ).order_by(Resume.id.desc()).first()
        if latest_resume:
            resume_id = latest_resume.id
    
    application = JobApplication(
        job_post_id=job_id,
        student_id=student.id,
        resume_id=resume_id,
        cover_letter=data.cover_letter if data else None,
        current_stage="applied",
    )
    db.add(application)
    
    # Notify recruiter
    company = db.query(Company).filter(Company.id == job.company_id).first()
    if company:
        # Notify primary contact
        primary = db.query(CompanyUser).filter(
            CompanyUser.company_id == company.id,
            CompanyUser.is_primary_contact == True
        ).first()
        if primary:
            try:
                notif = Notification(
                    user_id=primary.user_id,
                    title=f"New Application: {job.title}",
                    message=f"{student.full_name} ({student.enrollment_number}) applied for {job.title}."
                )
                db.add(notif)
            except Exception:
                pass
    
    db.commit()
    db.refresh(application)
    
    return {"message": "Application submitted successfully", "application_id": application.id}


@router.get("/public/my-applications")
def get_my_job_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all job applications for the current student."""
    if current_user.role != "student":
        return []
        
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        return []
    
    applications = db.query(JobApplication).filter(
        JobApplication.student_id == student.id
    ).order_by(JobApplication.applied_at.desc()).all()
    
    result = []
    for app in applications:
        job = db.query(JobPost).filter(JobPost.id == app.job_post_id).first()
        company = db.query(Company).filter(Company.id == job.company_id).first() if job else None
        
        result.append({
            "application_id": app.id,
            "job_id": job.id if job else None,
            "job_title": job.title if job else "Unknown",
            "company_name": company.name if company else "Unknown",
            "company_logo_url": company.logo_url if company else None,
            "role_type": job.role_type if job else "",
            "location": job.location if job else "",
            "current_stage": app.current_stage,
            "ai_match_score": app.ai_match_score,
            "applied_at": app.applied_at.isoformat() if app.applied_at else None,
            "updated_at": app.updated_at.isoformat() if app.updated_at else None,
        })
    
    return result
