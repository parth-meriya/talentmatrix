from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.company import Company, CompanyUser, JobPost, JobApplication, HiringPipelineStage, AICandidateMatch
from app.models.student import Student
from app.models.resume import Resume
from app.models.log import Notification
from app.schemas.company_schema import (
    CompanyUpdateRequest, JobPostCreateRequest, JobPostUpdateRequest,
    ApplicationStageUpdateRequest, JobApplicationRequest
)
from app.services.company_service import (
    get_recruiter_company, get_recruiter_dashboard,
    get_company_jobs, get_job_applicants, get_recruitment_analytics
)
from app.services.recruitment_ai_service import rank_candidates_for_job, auto_screen_applications

router = APIRouter(prefix="/companies", tags=["Company & Recruiter Portal"])


# ==========================================
# Helper
# ==========================================

def _get_company_or_403(db: Session, user: User) -> Company:
    """Get recruiter's company or raise 403."""
    company = get_recruiter_company(db, user.id)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No company profile found. Please register your company first."
        )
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
    """Get company profile details."""
    company = _get_company_or_403(db, current_user)
    company_user = db.query(CompanyUser).filter(CompanyUser.user_id == current_user.id).first()
    
    team_members = db.query(CompanyUser).filter(CompanyUser.company_id == company.id).all()
    team_list = []
    for member in team_members:
        u = db.query(User).filter(User.id == member.user_id).first()
        team_list.append({
            "id": member.id,
            "user_id": member.user_id,
            "email": u.email if u else "",
            "full_name": u.username or u.email if u else "",
            "designation": member.designation,
            "is_primary_contact": member.is_primary_contact,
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
        "is_verified": company.is_verified,
        "team_members": team_list,
        "current_user_designation": company_user.designation if company_user else None,
    }


@router.put("/profile")
def update_company_profile(
    data: CompanyUpdateRequest,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Update company profile details."""
    company = _get_company_or_403(db, current_user)
    
    update_fields = data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        if hasattr(company, field):
            setattr(company, field, value)
    
    db.commit()
    db.refresh(company)
    return {"message": "Company profile updated successfully", "company_id": company.id}


# ==========================================
# 3. JOB POST CRUD
# ==========================================

@router.post("/jobs")
def create_job_post(
    data: JobPostCreateRequest,
    current_user: User = Depends(RoleChecker(["recruiter"])),
    db: Session = Depends(get_db)
):
    """Create a new job post."""
    company = _get_company_or_403(db, current_user)
    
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
        status=data.status or "active",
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
    company = _get_company_or_403(db, current_user)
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
    company = _get_company_or_403(db, current_user)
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
    company = _get_company_or_403(db, current_user)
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
    company = _get_company_or_403(db, current_user)
    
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
    """Browse active job posts (student-facing)."""
    query = db.query(JobPost).filter(JobPost.status == "active")
    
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
    
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.status == "active").first()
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
