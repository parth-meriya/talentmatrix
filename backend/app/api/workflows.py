from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from fastapi.responses import FileResponse
import os
import uuid
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.institute import Institute, InstituteAdmin
from app.models.resume import Resume
from app.models.workflow import PlacementDrive, PlacementApplication, ResumeReview, VerificationScore
from app.models.log import ActivityLog, Notification
from app.models.learning import CareerInsight
from app.services.verification_engine import calculate_verification_score

router = APIRouter(prefix="/workflows", tags=["Workflows & Interconnected SaaS Operations"])


# Request & Response Schemas
class StudentReviewRequest(BaseModel):
    reason: Optional[str] = None

class ResumeReviewRequest(BaseModel):
    status: str  # approved or rejected
    feedback_comments: Optional[str] = None

class PlacementDriveCreateRequest(BaseModel):
    company_name: str
    company_logo_url: Optional[str] = None
    title: str
    description: Optional[str] = None
    role_title: str
    package_lpa: float = 0.0
    location: Optional[str] = None
    min_cgpa: float = 0.0
    min_verification_score: float = 0.0
    eligible_departments: Optional[List[str]] = None
    deadline: Optional[str] = None
    jd_url: Optional[str] = None
    jd_file_name: Optional[str] = None

class PlacementDriveUpdateRequest(BaseModel):
    company_name: Optional[str] = None
    company_logo_url: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    role_title: Optional[str] = None
    package_lpa: Optional[float] = None
    location: Optional[str] = None
    min_cgpa: Optional[float] = None
    min_verification_score: Optional[float] = None
    eligible_departments: Optional[List[str]] = None
    deadline: Optional[str] = None
    jd_url: Optional[str] = None
    jd_file_name: Optional[str] = None
    status: Optional[str] = None

class ApplicationStatusUpdateRequest(BaseModel):
    status: str  # applied, shortlisted, interview_scheduled, selected, rejected, offer_accepted
    interview_date: Optional[str] = None
    offer_letter_url: Optional[str] = None
    notes: Optional[str] = None


def notify_user(db: Session, user_id: int, title: str, message: str):
    """Helper to send in-app notifications to users."""
    try:
        notif = Notification(user_id=user_id, title=title, message=message)
        db.add(notif)
        db.commit()
    except Exception:
        db.rollback()


# ==========================================
# 1. STUDENT PROFILE APPROVAL WORKFLOW
# ==========================================

@router.get("/students/pending", response_model=List[Dict[str, Any]])
def get_pending_student_profiles(
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Returns a list of student profiles pending admin approval.
    """
    query = db.query(Student).filter(Student.profile_status == "pending")
    if current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            query = query.filter(Student.institute_id == admin_profile.institute_id)

    students = query.all()
    result = []
    for s in students:
        u = db.query(User).filter(User.id == s.user_id).first()
        r = db.query(Resume).filter(Resume.student_id == s.id).order_by(Resume.id.desc()).first()
        insight = db.query(CareerInsight).filter(CareerInsight.student_id == s.id).first()
        result.append({
            "student_id": s.id,
            "user_id": s.user_id,
            "full_name": s.full_name,
            "email": u.email if u else "",
            "enrollment_number": s.enrollment_number,
            "roll_number": s.roll_number or "N/A",
            "branch": s.branch or s.course or "N/A",
            "division": s.division or "N/A",
            "passing_year": s.passing_year or s.graduation_year or "N/A",
            "course": s.course or s.branch or "B.Tech",
            "current_cgpa": s.current_cgpa,
            "has_resume": bool(r),
            "resume_url": r.file_url if r else None,
            "resume_score": r.parsed_data.get("overall_score", 85) if r and r.parsed_data and isinstance(r.parsed_data, dict) else 80,
            "ai_recommendations": insight.ai_recommendations if insight and insight.ai_recommendations else ["Complete profile & upload active resume", "Take skill assessments for verification"],
            "created_at": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else "Recently"
        })
    return result


@router.post("/students/{student_id}/approve", response_model=Dict[str, Any])
def approve_student_profile(
    student_id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin approves student profile.
    Updates status to 'approved', activates user account, and recalculates verification score.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student record not found.")

    student.profile_status = "approved"
    student.is_active = True
    
    user = db.query(User).filter(User.id == student.user_id).first()
    if user:
        user.is_active = True

    db.commit()

    # Recalculate Candidate Verification Score
    score = calculate_verification_score(db, student.id)

    # Trigger Notification
    notify_user(
        db, student.user_id,
        "Profile Approved 🎉",
        f"Your student profile for {student.full_name} has been verified and approved by Institute Administration."
    )

    return {
        "message": f"Student {student.full_name} approved successfully.",
        "profile_status": "approved",
        "verification_score": score.overall_score,
        "badge": score.badge
    }


@router.post("/students/{student_id}/reject", response_model=Dict[str, Any])
def reject_student_profile(
    student_id: int,
    req: StudentReviewRequest,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin rejects student profile with feedback comments.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student record not found.")

    student.profile_status = "rejected"
    student.profile_rejection_reason = req.reason or "Profile information incomplete or unverified."
    db.commit()

    notify_user(
        db, student.user_id,
        "Profile Action Required ⚠️",
        f"Your profile review was rejected: {student.profile_rejection_reason}. Please update your profile details."
    )

    return {
        "message": f"Student {student.full_name} profile rejected.",
        "profile_status": "rejected",
        "reason": student.profile_rejection_reason
    }


# ==========================================
# 2. RESUME REVIEW WORKFLOW
# ==========================================

@router.get("/resumes/pending", response_model=List[Dict[str, Any]])
def get_pending_resumes(
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Lists resumes pending institute review.
    """
    query = db.query(Resume).filter(Resume.status == "pending")
    if current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            query = query.join(Student).filter(Student.institute_id == admin_profile.institute_id)

    resumes = query.order_by(Resume.id.desc()).all()
    result = []
    for r in resumes:
        s = db.query(Student).filter(Student.id == r.student_id).first()
        result.append({
            "resume_id": r.id,
            "student_id": r.student_id,
            "student_name": s.full_name if s else "Student Candidate",
            "enrollment_number": s.enrollment_number if s else "",
            "file_name": r.file_name,
            "file_url": r.file_url,
            "version_number": r.version_number,
            "uploaded_at": r.created_at.strftime("%Y-%m-%d %H:%M")
        })
    return result


@router.post("/resumes/{resume_id}/review", response_model=Dict[str, Any])
def review_resume(
    resume_id: int,
    req: ResumeReviewRequest,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin approves or rejects a resume with review feedback.
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    resume.status = req.status
    resume.review_feedback = req.feedback_comments or ("Approved by administration" if req.status == "approved" else "Please update formatted skills and resume summary.")
    
    # Save audit record
    review_record = ResumeReview(
        resume_id=resume.id,
        student_id=resume.student_id,
        reviewed_by_user_id=current_user.id,
        status=req.status,
        feedback_comments=resume.review_feedback
    )
    db.add(review_record)
    db.commit()

    # Recalculate Candidate Verification Score
    score = calculate_verification_score(db, resume.student_id)

    # Notify student
    student = db.query(Student).filter(Student.id == resume.student_id).first()
    if student:
        title = "Resume Approved ✅" if req.status == "approved" else "Resume Review Feedback 📄"
        msg = f"Your resume '{resume.file_name}' was {req.status}. Feedback: {resume.review_feedback}"
        notify_user(db, student.user_id, title, msg)

    return {
        "message": f"Resume {req.status} successfully.",
        "status": req.status,
        "verification_score": score.overall_score
    }


@router.get("/download-file")
def download_file_endpoint(path: str = Query(...), db: Session = Depends(get_db)):
    """
    Directly streams and downloads files (resumes or JDs) with proper attachment headers.
    If physical file on disk is absent, auto-synthesizes fallback document from DB record.
    """
    clean_path = path.lstrip("/")
    
    candidates = [
        clean_path,
        os.path.join("backend", clean_path),
        os.path.join("..", clean_path),
        os.path.abspath(clean_path)
    ]
    
    found_path = None
    for cand in candidates:
        if os.path.exists(cand) and os.path.isfile(cand):
            found_path = cand
            break

    if not found_path:
        # Fallback: Query database for matching file record and synthesize document on the fly
        from app.models.resume import Resume
        from app.models.student import Student
        from app.services.pdf_fallback_service import generate_fallback_pdf

        file_basename = os.path.basename(clean_path)
        matching_resume = db.query(Resume).filter(
            (Resume.file_url.like(f"%{file_basename}%")) | (Resume.file_name == file_basename)
        ).first()

        candidate_name = "Student Candidate"
        parsed_data = None
        orig_filename = file_basename
        student_details = {}

        if matching_resume:
            orig_filename = matching_resume.file_name or file_basename
            parsed_data = matching_resume.parsed_data or {}
            student = db.query(Student).filter(Student.id == matching_resume.student_id).first()
            if student:
                candidate_name = student.full_name or "Student Candidate"
                from app.models.user import User
                from app.models.student import Department
                user = db.query(User).filter(User.id == student.user_id).first()
                dept = db.query(Department).filter(Department.id == student.department_id).first() if student.department_id else None
                
                student_details = {
                    "enrollment_number": student.enrollment_number,
                    "department": dept.name if dept else "Computer Science",
                    "cgpa": student.current_cgpa,
                    "email": user.email if user else None
                }

        try:
            target_gen_path = candidates[0]
            found_path = generate_fallback_pdf(
                file_path=target_gen_path,
                candidate_name=candidate_name,
                file_name=orig_filename,
                parsed_data=parsed_data,
                student_details=student_details
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Requested file '{file_basename}' was not found on server."
            )
    
    filename = os.path.basename(found_path)
    return FileResponse(
        path=found_path,
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.post("/placement-drives/upload-jd", response_model=Dict[str, Any])
def upload_placement_drive_jd(
    file: UploadFile = File(...),
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin uploads a Job Description (JD) document in PDF format.
    """
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext != ".pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Job Description must be a PDF file (.pdf)."
        )

    contents = file.file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum 10MB limit."
        )

    safe_filename = f"{uuid.uuid4().hex}_{file.filename}"

    # Ensure static directories exist in both root and backend
    os.makedirs("static/jd", exist_ok=True)
    os.makedirs("backend/static/jd", exist_ok=True)

    with open(os.path.join("static", "jd", safe_filename), "wb") as f:
        f.write(contents)

    if os.path.exists("backend/static/jd"):
        with open(os.path.join("backend", "static", "jd", safe_filename), "wb") as f:
            f.write(contents)

    jd_url = f"/static/jd/{safe_filename}"
    return {
        "jd_url": jd_url,
        "jd_file_name": file.filename
    }


@router.post("/placement-drives/create", response_model=Dict[str, Any])
def create_placement_drive(
    req: PlacementDriveCreateRequest,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin creates a placement drive for candidates with optional JD PDF.
    """
    institute_id = 1
    if current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            institute_id = admin_profile.institute_id

    deadline_dt = None
    if req.deadline:
        try:
            deadline_dt = datetime.fromisoformat(req.deadline.replace("Z", "+00:00"))
        except Exception:
            deadline_dt = None

    drive = PlacementDrive(
        institute_id=institute_id,
        company_name=req.company_name,
        company_logo_url=req.company_logo_url,
        title=req.title,
        description=req.description,
        role_title=req.role_title,
        package_lpa=req.package_lpa,
        location=req.location or "Remote / Hybrid",
        min_cgpa=req.min_cgpa,
        min_verification_score=req.min_verification_score,
        eligible_departments=req.eligible_departments,
        deadline=deadline_dt,
        jd_url=req.jd_url,
        jd_file_name=req.jd_file_name
    )
    db.add(drive)
    db.commit()
    db.refresh(drive)

    # Notify all active students in the institute
    eligible_students = db.query(Student).filter(Student.institute_id == institute_id, Student.is_active == True).all()
    for st in eligible_students:
        if st.current_cgpa >= req.min_cgpa:
            notify_user(
                db, st.user_id,
                f"New Placement Drive: {req.company_name} 💼",
                f"{req.company_name} is hiring for {req.role_title} ({req.package_lpa} LPA). Check your eligibility and apply now!"
            )

    return {
        "message": "Placement drive created successfully.",
        "drive_id": drive.id,
        "company_name": drive.company_name
    }


@router.get("/placement-drives", response_model=List[Dict[str, Any]])
def get_placement_drives(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves placement drives with dynamic eligibility, application tracking, and JD PDF links.
    """
    query = db.query(PlacementDrive).filter(PlacementDrive.status == "active")

    student = None
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if student:
            query = query.filter(PlacementDrive.institute_id == student.institute_id)

    elif current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            query = query.filter(PlacementDrive.institute_id == admin_profile.institute_id)

    drives = query.order_by(PlacementDrive.id.desc()).all()
    result = []

    for d in drives:
        is_eligible = True
        has_applied = False
        application_status = None

        if student:
            # Calculate live verification score
            score_rec = db.query(VerificationScore).filter(VerificationScore.student_id == student.id).first()
            user_score = score_rec.overall_score if score_rec else 70.0

            if student.current_cgpa < d.min_cgpa or user_score < d.min_verification_score:
                is_eligible = False

            app = db.query(PlacementApplication).filter(
                PlacementApplication.drive_id == d.id,
                PlacementApplication.student_id == student.id
            ).first()
            if app:
                has_applied = True
                application_status = app.status

        apps_count = db.query(PlacementApplication).filter(PlacementApplication.drive_id == d.id).count()

        result.append({
            "id": d.id,
            "company_name": d.company_name,
            "company_logo_url": d.company_logo_url,
            "title": d.title,
            "role_title": d.role_title,
            "package_lpa": d.package_lpa,
            "location": d.location,
            "min_cgpa": d.min_cgpa,
            "min_verification_score": d.min_verification_score,
            "is_eligible": is_eligible,
            "has_applied": has_applied,
            "application_status": application_status,
            "applicant_count": apps_count,
            "jd_url": d.jd_url,
            "jd_file_name": d.jd_file_name,
            "deadline": d.deadline.strftime("%Y-%m-%d") if d.deadline else "Open",
            "created_at": d.created_at.strftime("%Y-%m-%d")
        })

    return result


@router.put("/placement-drives/{drive_id}", response_model=Dict[str, Any])
def update_placement_drive(
    drive_id: int,
    req: PlacementDriveUpdateRequest,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin updates an existing placement drive.
    """
    drive = db.query(PlacementDrive).filter(PlacementDrive.id == drive_id).first()
    if not drive:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement drive not found.")

    if req.company_name is not None:
        drive.company_name = req.company_name
    if req.title is not None:
        drive.title = req.title
    if req.role_title is not None:
        drive.role_title = req.role_title
    if req.package_lpa is not None:
        drive.package_lpa = req.package_lpa
    if req.location is not None:
        drive.location = req.location
    if req.min_cgpa is not None:
        drive.min_cgpa = req.min_cgpa
    if req.min_verification_score is not None:
        drive.min_verification_score = req.min_verification_score
    if req.jd_url is not None:
        drive.jd_url = req.jd_url
    if req.jd_file_name is not None:
        drive.jd_file_name = req.jd_file_name
    if req.status is not None:
        drive.status = req.status

    if req.deadline is not None:
        if req.deadline:
            try:
                drive.deadline = datetime.fromisoformat(req.deadline.replace("Z", "+00:00"))
            except Exception:
                pass
        else:
            drive.deadline = None

    db.commit()
    db.refresh(drive)
    return {"message": "Placement drive updated successfully.", "drive_id": drive.id}


@router.delete("/placement-drives/{drive_id}", response_model=Dict[str, Any])
def delete_placement_drive(
    drive_id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin deletes a placement drive.
    """
    drive = db.query(PlacementDrive).filter(PlacementDrive.id == drive_id).first()
    if not drive:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement drive not found.")

    db.delete(drive)
    db.commit()
    return {"message": "Placement drive deleted successfully."}


class ApplyDriveRequest(BaseModel):
    resume_id: Optional[int] = None

@router.post("/placement-drives/{drive_id}/apply", response_model=Dict[str, Any])
def apply_placement_drive(
    drive_id: int,
    req: Optional[ApplyDriveRequest] = None,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Student applies for an active placement drive with an optional resume choice.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    drive = db.query(PlacementDrive).filter(PlacementDrive.id == drive_id).first()
    if not drive:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement drive not found.")

    # Check existing application
    existing = db.query(PlacementApplication).filter(
        PlacementApplication.drive_id == drive_id,
        PlacementApplication.student_id == student.id
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You have already applied for this placement drive.")

    chosen_resume_id = req.resume_id if req else None
    if not chosen_resume_id:
        active_res = db.query(Resume).filter(Resume.student_id == student.id, Resume.is_active == True).first()
        if active_res:
            chosen_resume_id = active_res.id

    app = PlacementApplication(
        drive_id=drive.id,
        student_id=student.id,
        resume_id=chosen_resume_id,
        status="applied"
    )
    db.add(app)
    db.commit()

    notify_user(
        db, current_user.id,
        "Application Submitted 📤",
        f"You have successfully applied to {drive.company_name} for the role of {drive.role_title}."
    )

    return {
        "message": f"Successfully applied for {drive.company_name}.",
        "application_id": app.id,
        "status": "applied"
    }


@router.get("/placement-drives/{drive_id}/applicants", response_model=List[Dict[str, Any]])
def get_drive_applicants(
    drive_id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Renders roster of applicants for a specific placement drive for Institute Admin review.
    """
    apps = db.query(PlacementApplication).filter(PlacementApplication.drive_id == drive_id).all()
    result = []
    for a in apps:
        st = db.query(Student).filter(Student.id == a.student_id).first()
        if not st:
            continue
        
        v_score = db.query(VerificationScore).filter(VerificationScore.student_id == st.id).first()
        res = db.query(Resume).filter(Resume.id == a.resume_id).first() if a.resume_id else None

        result.append({
            "id": a.id,
            "drive_id": a.drive_id,
            "student_id": st.id,
            "student_name": st.full_name,
            "enrollment_number": st.enrollment_number,
            "cgpa": st.current_cgpa,
            "status": a.status,
            "overall_score": v_score.overall_score if v_score else 70.0,
            "badge": v_score.badge if v_score else "Pending",
            "resume_id": a.resume_id,
            "resume_file_name": res.file_name if res else None,
            "resume_version": res.version_number if res else None,
            "resume_file_url": res.file_url if res else None,
            "interview_date": a.interview_date.strftime("%Y-%m-%d %H:%M") if a.interview_date else None,
            "notes": a.notes,
            "applied_at": a.applied_at.strftime("%Y-%m-%d")
        })
    return result


@router.patch("/placement-applications/{app_id}/status", response_model=Dict[str, Any])
def update_application_status(
    app_id: int,
    req: ApplicationStatusUpdateRequest,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin updates candidate application status (shortlisted, interview_scheduled, selected, offer_accepted).
    """
    app = db.query(PlacementApplication).filter(PlacementApplication.id == app_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application record not found.")

    app.status = req.status
    if req.offer_letter_url:
        app.offer_letter_url = req.offer_letter_url
    if req.notes:
        app.notes = req.notes

    if req.interview_date:
        try:
            app.interview_date = datetime.fromisoformat(req.interview_date.replace("Z", "+00:00"))
        except Exception:
            pass

    db.commit()

    # Notify student of status update
    student = db.query(Student).filter(Student.id == app.student_id).first()
    drive = db.query(PlacementDrive).filter(PlacementDrive.id == app.drive_id).first()
    if student and drive:
        status_readable = req.status.replace("_", " ").capitalize()
        notify_user(
            db, student.user_id,
            f"Placement Update: {drive.company_name} 🌟",
            f"Your application status for {drive.company_name} ({drive.role_title}) has been updated to: {status_readable}."
        )

    return {
        "message": f"Application status updated to {req.status}.",
        "status": req.status
    }


@router.get("/placement-applications/student", response_model=List[Dict[str, Any]])
def get_student_applications(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns all placement applications submitted by the current student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        return []

    apps = db.query(PlacementApplication).filter(PlacementApplication.student_id == student.id).order_by(PlacementApplication.id.desc()).all()
    result = []
    for a in apps:
        drive = db.query(PlacementDrive).filter(PlacementDrive.id == a.drive_id).first()
        result.append({
            "id": a.id,
            "drive_id": a.drive_id,
            "company_name": drive.company_name if drive else "Company",
            "role_title": drive.role_title if drive else "Position",
            "package_lpa": drive.package_lpa if drive else 0.0,
            "status": a.status,
            "interview_date": a.interview_date.strftime("%Y-%m-%d %H:%M") if a.interview_date else None,
            "offer_letter_url": a.offer_letter_url,
            "notes": a.notes,
            "applied_at": a.applied_at.strftime("%Y-%m-%d")
        })
    return result


# ==========================================
# 4. CANDIDATE VERIFICATION SCORE API
# ==========================================

@router.get("/students/{student_id}/verification-score", response_model=Dict[str, Any])
def get_student_verification_score(
    student_id: int,
    db: Session = Depends(get_db)
):
    """
    Calculates and returns live Candidate Verification Score.
    """
    score = calculate_verification_score(db, student_id)
    return {
        "student_id": student_id,
        "overall_score": score.overall_score,
        "confidence_score": score.confidence_score,
        "resume_quality_score": score.resume_quality_score,
        "profile_completion_score": score.profile_completion_score,
        "assessment_score": score.assessment_score,
        "project_quality_score": score.project_quality_score,
        "readiness_status": score.readiness_status,
        "badge": score.badge,
        "updated_at": score.updated_at.strftime("%Y-%m-%d %H:%M")
    }


# ==========================================
# 5. INTERVIEW & OFFER MANAGEMENT APIS
# ==========================================

class ScheduleInterviewRequest(BaseModel):
    application_id: int
    interview_type: str = "Technical"  # Online, Offline, Technical, HR, Group Discussion
    meeting_link: Optional[str] = None
    venue: Optional[str] = None
    scheduled_at: str  # ISO string
    instructions: Optional[str] = None

@router.post("/interviews/schedule", response_model=Dict[str, Any])
def schedule_interview(
    req: ScheduleInterviewRequest,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin schedules an interview for a candidate application.
    Automatically updates application status to 'interview_scheduled' and notifies student.
    """
    app = db.query(PlacementApplication).filter(PlacementApplication.id == req.application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement application not found.")

    drive = db.query(PlacementDrive).filter(PlacementDrive.id == app.drive_id).first()
    student = db.query(Student).filter(Student.id == app.student_id).first()

    scheduled_dt = datetime.fromisoformat(req.scheduled_at.replace("Z", "+00:00"))

    from app.models.workflow import Interview
    interview = Interview(
        application_id=app.id,
        drive_id=app.drive_id,
        student_id=app.student_id,
        interview_type=req.interview_type,
        meeting_link=req.meeting_link,
        venue=req.venue,
        scheduled_at=scheduled_dt,
        instructions=req.instructions,
        status="scheduled"
    )
    db.add(interview)

    app.status = "interview_scheduled"
    app.interview_date = scheduled_dt
    db.commit()

    if student and drive:
        notify_user(
            db, student.user_id,
            f"Interview Scheduled: {drive.company_name} 🗓️",
            f"Your {req.interview_type} interview for {drive.company_name} is scheduled for {scheduled_dt.strftime('%b %d, %Y %I:%M %p')}."
        )

    return {
        "message": f"Interview scheduled for {student.full_name if student else 'Candidate'}.",
        "interview_id": interview.id,
        "scheduled_at": scheduled_dt.strftime("%Y-%m-%d %H:%M")
    }


@router.post("/placement-applications/{app_id}/upload-offer", response_model=Dict[str, Any])
def upload_offer_letter(
    app_id: int,
    file: UploadFile = File(...),
    salary_offered: Optional[float] = Query(0.0),
    joining_date: Optional[str] = Query(None),
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin uploads official Offer Letter PDF for a candidate application.
    Updates application status to 'offer_released' and notifies student.
    """
    app = db.query(PlacementApplication).filter(PlacementApplication.id == app_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement application not found.")

    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext != ".pdf":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Offer Letter must be a PDF document (.pdf).")

    contents = file.file.read()
    safe_filename = f"offer_{uuid.uuid4().hex}_{file.filename}"

    os.makedirs("static/offers", exist_ok=True)
    os.makedirs("backend/static/offers", exist_ok=True)

    with open(os.path.join("static", "offers", safe_filename), "wb") as f:
        f.write(contents)
    if os.path.exists("backend/static/offers"):
        with open(os.path.join("backend", "static", "offers", safe_filename), "wb") as f:
            f.write(contents)

    offer_url = f"/static/offers/{safe_filename}"
    app.offer_letter_url = offer_url
    app.status = "offer_released"
    if salary_offered:
        app.salary_offered = salary_offered
    if joining_date:
        try:
            app.joining_date = datetime.fromisoformat(joining_date.replace("Z", "+00:00"))
        except Exception:
            pass

    db.commit()

    student = db.query(Student).filter(Student.id == app.student_id).first()
    drive = db.query(PlacementDrive).filter(PlacementDrive.id == app.drive_id).first()
    if student and drive:
        notify_user(
            db, student.user_id,
            f"Offer Letter Released 🎉 - {drive.company_name}",
            f"Congratulations! {drive.company_name} has issued your official Offer Letter ({app.salary_offered or drive.package_lpa} LPA). Review and accept now."
        )

    return {
        "message": "Offer Letter uploaded successfully.",
        "offer_letter_url": offer_url,
        "status": "offer_released"
    }


@router.put("/placement-applications/{app_id}/accept-offer", response_model=Dict[str, Any])
def accept_placement_offer(
    app_id: int,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Student accepts an official placement offer letter.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    app = db.query(PlacementApplication).filter(PlacementApplication.id == app_id, PlacementApplication.student_id == student.id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement application not found.")

    app.status = "offer_accepted"
    app.offer_accepted_at = datetime.now(timezone.utc)
    db.commit()

    drive = db.query(PlacementDrive).filter(PlacementDrive.id == app.drive_id).first()
    log_activity(db, current_user.id, f"Accepted Offer from {drive.company_name if drive else 'Company'}")
    
    # Notify Institute Admins
    admins = db.query(InstituteAdmin).filter(InstituteAdmin.institute_id == student.institute_id).all()
    for ap in admins:
        notify_user(
            db, ap.user_id,
            f"Placement Offer Accepted 🎉",
            f"Student {student.full_name} ({student.enrollment_number}) has accepted the placement offer from {drive.company_name if drive else 'Company'}."
        )

    return {
        "message": f"Congratulations! You have accepted the placement offer from {drive.company_name if drive else 'Company'}.",
        "status": "offer_accepted"
    }


@router.put("/placement-applications/{app_id}/decline-offer", response_model=Dict[str, Any])
def decline_placement_offer(
    app_id: int,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Student declines a placement offer letter.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    app = db.query(PlacementApplication).filter(PlacementApplication.id == app_id, PlacementApplication.student_id == student.id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Placement application not found.")

    app.status = "offer_declined"
    db.commit()

    drive = db.query(PlacementDrive).filter(PlacementDrive.id == app.drive_id).first()
    log_activity(db, current_user.id, f"Declined Offer from {drive.company_name if drive else 'Company'}")

    return {
        "message": f"Placement offer from {drive.company_name if drive else 'Company'} declined.",
        "status": "offer_declined"
    }
