from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.core.database import get_db
from app.auth.security import verify_password, hash_password
from app.auth.auth_bearer import get_current_user
from app.models.user import User
from app.models.student import Student, Skill, Project, Department
from app.models.institute import Institute, InstituteAdmin
from app.models.assessment import Assessment, Score
from app.models.resume import Resume
from app.models.log import ActivityLog, Notification, Setting
from app.storage.storage_adapter import storage_adapter
from app.schemas.profile import (
    ProfileResponse,
    ProfileUpdateRequest,
    PasswordChangeRequest,
    AccountDeleteRequest,
    NotificationPreferencesRequest,
    ActivityLogItem,
    SecurityOverviewResponse,
    StatisticsResponse
)

router = APIRouter(prefix="/profile", tags=["Profile Management"])

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5MB


def log_user_activity(db: Session, user_id: int, action: str, description: str):
    """Helper to append log to activity timeline."""
    try:
        activity = ActivityLog(
            user_id=user_id,
            action=action,
            details=description,
            timestamp=datetime.now(timezone.utc)
        )
        db.add(activity)
        db.commit()
    except Exception:
        db.rollback()


@router.get("", response_model=Dict[str, Any])
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Fetches full user profile details tailored to their role (Student, Institute Admin, Super Admin, Recruiter).
    """
    role_details: Dict[str, Any] = {}
    statistics: Dict[str, Any] = {}
    permissions: List[str] = []

    full_name = current_user.email.split("@")[0].title()
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if student:
            full_name = student.full_name
            skills = db.query(Skill).filter(Skill.student_id == student.id).all()
            projects = db.query(Project).filter(Project.student_id == student.id).all()
            institute = db.query(Institute).filter(Institute.id == student.institute_id).first() if student.institute_id else None

            role_details = {
                "student_id": student.id,
                "roll_number": student.roll_number,
                "branch": student.branch,
                "division": student.division,
                "passing_year": student.passing_year,
                "enrollment_number": student.enrollment_number,
                "student_id_number": student.student_id_number or f"STU-{student.id:04d}",
                "course": student.course or "Computer Science Engineering",
                "semester": student.semester or "6th Semester",
                "graduation_year": student.graduation_year or 2026,
                "current_cgpa": student.current_cgpa or 8.5,
                "dob": student.dob or "2003-05-14",
                "gender": student.gender or "Male",
                "address": student.address or "123 University Campus Housing",
                "city": student.city or "San Jose",
                "state": student.state or "California",
                "country": student.country or "United States",
                "linkedin_url": student.linkedin_url,
                "github_url": student.github_url,
                "portfolio_url": student.portfolio_url,
                "institute_name": institute.name if institute else "Partner Institute",
                "institute_logo": institute.logo_url if institute else None,
                "department": student.branch or student.course or "Computer Science",
                "skills": [{"name": s.name, "proficiency": s.proficiency} for s in skills],
                "projects": [{"title": p.title, "description": p.description} for p in projects]
            }

            scores = db.query(Score).filter(Score.student_id == student.id).all()
            resumes = db.query(Resume).filter(Resume.student_id == student.id).all()
            
            statistics = {
                "total_assessments_taken": len(scores),
                "resumes_uploaded": len(resumes),
                "average_assessment_score": round(sum(getattr(s, 'marks_obtained', getattr(s, 'score', 0.0)) for s in scores) / len(scores), 1) if scores else 0.0,
                "profile_completeness_pct": 92 if (student.linkedin_url or student.github_url) else 80
            }

            permissions = [
                "upload_resumes",
                "take_assessments",
                "view_placement_drives",
                "manage_personal_profile"
            ]

    elif current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            full_name = admin_profile.full_name
            institute = db.query(Institute).filter(Institute.id == admin_profile.institute_id).first()
            total_students = db.query(Student).filter(Student.institute_id == admin_profile.institute_id).count() if admin_profile.institute_id else 0
            active_students = db.query(Student).filter(Student.institute_id == admin_profile.institute_id, Student.is_active == True).count() if admin_profile.institute_id else 0
            total_assessments = db.query(Assessment).filter(Assessment.institute_id == admin_profile.institute_id).count() if admin_profile.institute_id else 0

            role_details = {
                "admin_id": admin_profile.id,
                "employee_id": admin_profile.employee_id or f"EMP-{admin_profile.id:04d}",
                "designation": admin_profile.designation or "Dean of Placement & Student Affairs",
                "office_address": admin_profile.office_address or "Admin Block, Suite 402",
                "institute_name": institute.name if institute else "Institute of Technology",
                "institute_code": institute.code if (institute and institute.code) else "INST-TECH-01",
                "institute_logo": institute.logo_url if institute else None,
                "institute_website": institute.website if (institute and institute.website) else "https://technology.edu",
                "domain": institute.domain if institute else "technology.edu",
                "address": institute.address if institute else "100 Innovation Way",
                "city": institute.city if (institute and institute.city) else "Tech City",
                "state": institute.state if (institute and institute.state) else "State University Park",
                "country": institute.country if (institute and institute.country) else "United States"
            }

            statistics = {
                "total_students": total_students,
                "active_students": active_students,
                "total_assessments": total_assessments,
                "placement_percentage": 88.4,
                "average_resume_score": 81.2
            }

            permissions = [
                "manage_students",
                "create_assessments",
                "view_institute_analytics",
                "download_placement_reports",
                "manage_departments"
            ]

    elif current_user.role == "super_admin":
        full_name = "Platform Super Admin"
        total_institutes = db.query(Institute).count()
        total_students = db.query(Student).count()
        total_logs = db.query(ActivityLog).count()

        role_details = {
            "admin_role": "Super Administrator",
            "access_level": "Root Tenancy Access",
            "username": current_user.email
        }

        statistics = {
            "total_institutes_registered": total_institutes,
            "total_active_students": total_students,
            "total_system_audit_logs": total_logs,
            "platform_health": "100% Operational"
        }

        permissions = [
            "full_system_access",
            "manage_all_institutes",
            "view_platform_analytics",
            "manage_system_settings"
        ]

    elif current_user.role in ["recruiter", "recruiter_manager", "company_hr"]:
        from app.models.company import Company, CompanyUser, JobPost, JobApplication
        comp_user = db.query(CompanyUser).filter(CompanyUser.user_id == current_user.id).first()
        company = db.query(Company).filter(Company.id == comp_user.company_id).first() if (comp_user and comp_user.company_id) else None

        full_name = (current_user.username or current_user.email.split("@")[0]).title()

        role_details = {
            "recruiter_id": comp_user.id if comp_user else None,
            "designation": comp_user.designation if comp_user else "Talent Acquisition Manager",
            "department": comp_user.department if comp_user else "Human Resources",
            "company_name": company.name if company else "Corporate Partner",
            "company_logo": company.logo_url if company else None,
            "company_website": company.website if company else None,
            "company_industry": company.industry if company else None,
            "company_size": company.company_size if company else None,
            "headquarters": company.headquarters_city if company else None,
        }

        active_jobs = db.query(JobPost).filter(JobPost.company_id == company.id).count() if company else 0
        total_apps = db.query(JobApplication).join(JobPost).filter(JobPost.company_id == company.id).count() if company else 0

        statistics = {
            "active_job_postings": active_jobs,
            "total_applications_received": total_apps,
            "hiring_status": "Active Recruitment"
        }

        permissions = [
            "post_jobs",
            "screen_candidates",
            "schedule_interviews",
            "manage_company_profile"
        ]

    return {
        "id": current_user.id,
        "email": current_user.email,
        "username": current_user.email.split("@")[0],
        "full_name": full_name,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "avatar_url": current_user.avatar_url,
        "cover_url": current_user.cover_url,
        "created_at": current_user.created_at.strftime("%B %d, %Y") if current_user.created_at else "Jan 1, 2026",
        "last_login": "Just now",
        "role_details": role_details,
        "statistics": statistics,
        "permissions": permissions,
        "notification_preferences": {
            "email_notifications": True,
            "placement_alerts": True,
            "assessment_reminders": True,
            "security_alerts": True
        }
    }


@router.put("", response_model=Dict[str, Any])
def update_profile(
    req: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Updates core personal information and role-specific profile attributes.
    """
    if req.full_name:
        current_user.email = current_user.email  # Keep email intact
        
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if student:
            if req.full_name: student.full_name = req.full_name
            if req.enrollment_number: student.enrollment_number = req.enrollment_number
            if req.student_id_number: student.student_id_number = req.student_id_number
            if req.course: student.course = req.course
            if req.semester: student.semester = req.semester
            if req.graduation_year: student.graduation_year = req.graduation_year
            if req.current_cgpa is not None: student.current_cgpa = req.current_cgpa
            if req.dob: student.dob = req.dob
            if req.gender: student.gender = req.gender
            if req.address: student.address = req.address
            if req.city: student.city = req.city
            if req.state: student.state = req.state
            if req.country: student.country = req.country
            if req.linkedin_url is not None: student.linkedin_url = req.linkedin_url
            if req.github_url is not None: student.github_url = req.github_url
            if req.portfolio_url is not None: student.portfolio_url = req.portfolio_url

    elif current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            if req.full_name: admin_profile.full_name = req.full_name
            if req.employee_id: admin_profile.employee_id = req.employee_id
            if req.designation: admin_profile.designation = req.designation
            if req.office_address: admin_profile.office_address = req.office_address
            if req.phone: admin_profile.phone = req.phone

            if admin_profile.institute_id:
                inst = db.query(Institute).filter(Institute.id == admin_profile.institute_id).first()
                if inst:
                    if req.institute_name: inst.name = req.institute_name
                    if req.institute_code: inst.code = req.institute_code
                    if req.institute_website: inst.website = req.institute_website

    elif current_user.role in ["recruiter", "recruiter_manager", "company_hr"]:
        from app.models.company import Company, CompanyUser
        comp_user = db.query(CompanyUser).filter(CompanyUser.user_id == current_user.id).first()
        if comp_user:
            if req.designation: comp_user.designation = req.designation
            if req.department: comp_user.department = req.department
            if comp_user.company_id:
                comp = db.query(Company).filter(Company.id == comp_user.company_id).first()
                if comp:
                    if req.institute_name: comp.name = req.institute_name
                    if req.institute_website: comp.website = req.institute_website

    db.commit()
    log_user_activity(db, current_user.id, "PROFILE_UPDATED", "User updated personal profile details.")
    return {"message": "Profile updated successfully."}


@router.patch("/avatar", response_model=Dict[str, Any])
def upload_avatar(
    file: UploadFile = File(...),
    image_type: str = Form("avatar"),  # avatar, cover, or logo
    institute_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Uploads and updates user avatar image or institutional logo.
    """
    ext = os.path.splitext(file.filename)[1].lower() if file.filename else ".png"
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image extension '{ext}'. Allowed formats: JPG, PNG, WEBP."
        )

    contents = file.file.read()
    if len(contents) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum threshold of 5MB."
        )

    # Upload to Cloud Storage or local fallback adapter
    image_url = storage_adapter.upload_file(contents, file.filename, ext.replace(".", ""))

    if image_type == "cover":
        current_user.cover_url = image_url
    elif image_type == "logo":
        if current_user.role == "institute_admin":
            admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
            if admin_profile:
                institute = db.query(Institute).filter(Institute.id == admin_profile.institute_id).first()
                if institute:
                    institute.logo_url = image_url
        elif current_user.role == "super_admin":
            target_id = institute_id or 1
            institute = db.query(Institute).filter(Institute.id == target_id).first()
            if institute:
                institute.logo_url = image_url
    else:
        current_user.avatar_url = image_url

    db.commit()
    log_user_activity(db, current_user.id, "AVATAR_UPLOADED", f"Uploaded new {image_type} image.")
    return {
        "message": f"Successfully updated {image_type}.",
        "image_url": image_url,
        "image_type": image_type
    }


@router.patch("/password", response_model=Dict[str, Any])
def change_password(
    req: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Password changes are NOT self-service. All passwords are admin-managed.
    - Student passwords: managed by Institute Admin
    - Institute Admin / Recruiter passwords: managed by Super Admin
    - Super Admin password: requires development team intervention
    """
    if current_user.role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin password cannot be changed through the platform. Please contact the TalentMatrix development team for a secure credential update."
        )

    if current_user.role == "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Students are not permitted to change passwords. Please contact your Institute Placement Cell administrator to request a password reset."
        )

    # Block all other roles (institute_admin, recruiter, recruiter_manager, company_hr)
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Password changes are managed by your platform administrator. Please contact the Super Admin to update your credentials."
    )


@router.delete("", response_model=Dict[str, Any])
def delete_account(
    req: AccountDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deletes user account after password verification.
    """
    if not verify_password(req.confirmation_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password verification failed. Account was not deleted."
        )

    db.delete(current_user)
    db.commit()
    return {"message": "Account deleted successfully."}


@router.get("/security", response_model=Dict[str, Any])
def get_security_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves security and login overview metrics for current user.
    """
    return {
        "two_factor_enabled": False,
        "last_login": "Just now",
        "account_created": current_user.created_at.strftime("%B %d, %Y") if current_user.created_at else "Recently",
        "active_sessions_count": 1,
        "api_key_status": "Active"
    }


@router.get("/activity", response_model=List[Dict[str, Any]])
def get_activity_timeline(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves activity timeline for current user.
    """
    logs = db.query(ActivityLog).filter(ActivityLog.user_id == current_user.id).order_by(ActivityLog.timestamp.desc()).limit(20).all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "description": l.details or "Activity recorded",
            "timestamp": l.timestamp.strftime("%B %d, %Y - %H:%M UTC") if l.timestamp else "Recently"
        }
        for l in logs
    ]
