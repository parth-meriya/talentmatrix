import logging
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any, List, Optional

from app.models.company import Company, CompanyUser, JobPost, JobApplication, HiringPipelineStage, AICandidateMatch
from app.models.student import Student
from app.models.resume import Resume
from app.models.user import User

logger = logging.getLogger(__name__)


def get_recruiter_company(db: Session, user_id: int) -> Optional[Company]:
    """Get the company associated with a recruiter user."""
    company_user = db.query(CompanyUser).filter(CompanyUser.user_id == user_id).first()
    if not company_user:
        return None
    return db.query(Company).filter(Company.id == company_user.company_id).first()


def get_recruiter_dashboard(db: Session, user_id: int) -> Dict[str, Any]:
    """Aggregate recruiter dashboard metrics."""
    company = get_recruiter_company(db, user_id)
    if not company:
        return {"error": "No company found for this recruiter"}

    company_id = company.id
    
    total_jobs = db.query(func.count(JobPost.id)).filter(JobPost.company_id == company_id).scalar() or 0
    active_jobs = db.query(func.count(JobPost.id)).filter(
        JobPost.company_id == company_id, JobPost.status == "active"
    ).scalar() or 0
    
    total_applicants = db.query(func.count(JobApplication.id)).join(JobPost).filter(
        JobPost.company_id == company_id
    ).scalar() or 0

    # Pipeline breakdown
    stage_counts = {}
    for stage in ["applied", "screening", "shortlisted", "interview", "technical_test", "hr_round", "offer", "hired", "rejected"]:
        count = db.query(func.count(JobApplication.id)).join(JobPost).filter(
            JobPost.company_id == company_id,
            JobApplication.current_stage == stage
        ).scalar() or 0
        stage_counts[stage] = count

    # Recent applications (last 10)
    recent_apps = db.query(JobApplication).join(JobPost).filter(
        JobPost.company_id == company_id
    ).order_by(JobApplication.applied_at.desc()).limit(10).all()

    recent_list = []
    for app in recent_apps:
        student = db.query(Student).filter(Student.id == app.student_id).first()
        job = db.query(JobPost).filter(JobPost.id == app.job_post_id).first()
        recent_list.append({
            "id": app.id,
            "student_name": student.full_name if student else "Unknown",
            "enrollment_number": student.enrollment_number if student else "",
            "branch": student.branch if student else "",
            "job_title": job.title if job else "",
            "current_stage": app.current_stage,
            "ai_match_score": app.ai_match_score,
            "applied_at": app.applied_at.isoformat() if app.applied_at else None,
        })

    return {
        "company_name": company.name,
        "company_id": company.id,
        "is_verified": company.is_verified,
        "total_job_posts": total_jobs,
        "active_job_posts": active_jobs,
        "total_applicants": total_applicants,
        "shortlisted_count": stage_counts.get("shortlisted", 0),
        "interview_count": stage_counts.get("interview", 0),
        "offer_count": stage_counts.get("offer", 0),
        "hired_count": stage_counts.get("hired", 0),
        "rejected_count": stage_counts.get("rejected", 0),
        "recent_applications": recent_list,
        "pipeline_summary": stage_counts,
    }


def get_company_jobs(db: Session, company_id: int) -> List[Dict[str, Any]]:
    """List all jobs for a company with applicant counts."""
    jobs = db.query(JobPost).filter(JobPost.company_id == company_id).order_by(JobPost.created_at.desc()).all()
    
    result = []
    for job in jobs:
        applicant_count = db.query(func.count(JobApplication.id)).filter(
            JobApplication.job_post_id == job.id
        ).scalar() or 0
        
        shortlisted = db.query(func.count(JobApplication.id)).filter(
            JobApplication.job_post_id == job.id,
            JobApplication.current_stage.in_(["shortlisted", "interview", "technical_test", "hr_round", "offer", "hired"])
        ).scalar() or 0

        result.append({
            "id": job.id,
            "title": job.title,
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
            "status": job.status,
            "is_featured": job.is_featured,
            "views_count": job.views_count,
            "applicant_count": applicant_count,
            "shortlisted_count": shortlisted,
            "application_deadline": job.application_deadline.isoformat() if job.application_deadline else None,
            "created_at": job.created_at.isoformat() if job.created_at else None,
        })
    
    return result


def get_job_applicants(db: Session, job_post_id: int) -> List[Dict[str, Any]]:
    """Get all applicants for a specific job with student details."""
    applications = db.query(JobApplication).filter(
        JobApplication.job_post_id == job_post_id
    ).order_by(JobApplication.ai_match_score.desc().nullslast(), JobApplication.applied_at.desc()).all()

    result = []
    for app in applications:
        student = db.query(Student).filter(Student.id == app.student_id).first()
        if not student:
            continue
        
        # Get user details
        user = db.query(User).filter(User.id == student.user_id).first()
        
        # Get latest resume info
        resume = None
        if app.resume_id:
            resume = db.query(Resume).filter(Resume.id == app.resume_id).first()

        # Get AI match data
        ai_match = db.query(AICandidateMatch).filter(
            AICandidateMatch.job_post_id == job_post_id,
            AICandidateMatch.student_id == app.student_id
        ).first()

        # Get pipeline stages
        stages = db.query(HiringPipelineStage).filter(
            HiringPipelineStage.application_id == app.id
        ).order_by(HiringPipelineStage.stage_order).all()

        result.append({
            "application_id": app.id,
            "student_id": student.id,
            "student_name": student.full_name,
            "email": user.email if user else "",
            "enrollment_number": student.enrollment_number,
            "branch": student.branch,
            "division": student.division,
            "passing_year": student.passing_year,
            "cgpa": student.current_cgpa,
            "current_stage": app.current_stage,
            "ai_match_score": ai_match.overall_score if ai_match else app.ai_match_score,
            "skill_match_score": ai_match.skill_match_score if ai_match else None,
            "recommendation": ai_match.recommendation if ai_match else None,
            "cover_letter": app.cover_letter,
            "recruiter_notes": app.recruiter_notes,
            "resume_url": resume.file_url if resume else None,
            "applied_at": app.applied_at.isoformat() if app.applied_at else None,
            "pipeline_stages": [
                {
                    "id": s.id,
                    "stage_name": s.stage_name,
                    "stage_order": s.stage_order,
                    "status": s.status,
                    "feedback": s.feedback,
                    "score": s.score,
                    "scheduled_at": s.scheduled_at.isoformat() if s.scheduled_at else None,
                    "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                }
                for s in stages
            ],
        })
    
    return result


def get_recruitment_analytics(db: Session, company_id: int) -> Dict[str, Any]:
    """Generate recruitment analytics for a company."""
    jobs = db.query(JobPost).filter(JobPost.company_id == company_id).all()
    job_ids = [j.id for j in jobs]
    
    if not job_ids:
        return {
            "total_jobs": 0,
            "total_applications": 0,
            "funnel": {},
            "role_type_breakdown": {},
            "top_jobs": [],
        }
    
    total_apps = db.query(func.count(JobApplication.id)).filter(
        JobApplication.job_post_id.in_(job_ids)
    ).scalar() or 0

    # Funnel data
    funnel = {}
    for stage in ["applied", "screening", "shortlisted", "interview", "technical_test", "hr_round", "offer", "hired", "rejected"]:
        count = db.query(func.count(JobApplication.id)).filter(
            JobApplication.job_post_id.in_(job_ids),
            JobApplication.current_stage == stage
        ).scalar() or 0
        funnel[stage] = count

    # Role type breakdown
    role_breakdown = {}
    for job in jobs:
        rt = job.role_type or "Other"
        role_breakdown[rt] = role_breakdown.get(rt, 0) + 1

    # Top jobs by applicant count
    top_jobs = []
    for job in sorted(jobs, key=lambda j: db.query(func.count(JobApplication.id)).filter(
        JobApplication.job_post_id == j.id).scalar() or 0, reverse=True)[:5]:
        app_count = db.query(func.count(JobApplication.id)).filter(
            JobApplication.job_post_id == job.id).scalar() or 0
        top_jobs.append({
            "id": job.id,
            "title": job.title,
            "applicant_count": app_count,
            "status": job.status,
        })

    # Offer acceptance rate
    offers = funnel.get("offer", 0) + funnel.get("hired", 0)
    hired = funnel.get("hired", 0)
    acceptance_rate = round((hired / offers * 100), 1) if offers > 0 else 0.0

    return {
        "total_jobs": len(jobs),
        "active_jobs": len([j for j in jobs if j.status == "active"]),
        "total_applications": total_apps,
        "funnel": funnel,
        "role_type_breakdown": role_breakdown,
        "top_jobs": top_jobs,
        "offer_acceptance_rate": acceptance_rate,
        "average_applicants_per_job": round(total_apps / len(jobs), 1) if jobs else 0,
    }
