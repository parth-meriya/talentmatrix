from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Body
from sqlalchemy.orm import Session
import os
import hashlib
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.institute import InstituteAdmin
from app.models.resume import Resume
from app.models.workflow import ResumeReview
from app.models.log import ActivityLog, Notification
from app.services.resume_service import resume_analysis_service
from app.services.verification_engine import calculate_verification_score
from app.storage.storage_adapter import storage_adapter

router = APIRouter(tags=["Resume Lifecycle & Review Module"])

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB limit


class ResumeReviewSubmission(BaseModel):
    resume_id: int
    status: str  # approved, rejected, needs_revision
    review_rating: float = 4.0  # 1.0 to 5.0
    feedback_comments: Optional[str] = None
    checklist: Optional[Dict[str, bool]] = None


def notify_user(db: Session, user_id: int, title: str, message: str):
    """Helper to send in-app notifications."""
    try:
        notif = Notification(user_id=user_id, title=title, message=message)
        db.add(notif)
        db.commit()
    except Exception:
        db.rollback()


def log_activity(db: Session, user_id: int, action: str, module: str = "Resume"):
    """Helper to record audit activity logs."""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        log = ActivityLog(
            user_id=user_id,
            action=action,
            affected_module=module,
            user_email=user.email if user else "user@talentmatrix.com"
        )
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()


@router.post("/resume/upload", response_model=Dict[str, Any])
@router.post("/resumes/upload", response_model=Dict[str, Any])
def upload_resume(
    file: UploadFile = File(...),
    roll_number: Optional[str] = Form(None),
    branch: Optional[str] = Form(None),
    division: Optional[str] = Form(None),
    passing_year: Optional[int] = Form(None),
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Student uploads resume (PDF/DOCX <10MB) along with candidate details (Roll No, Branch, Division, Passing Year).
    Creates a new version (v1, v2, v3...), sets status to 'pending',
    preserves old active resume, parses ATS data, and alerts Institute Admin.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    if roll_number is not None and roll_number.strip():
        student.roll_number = roll_number.strip()
    if branch is not None and branch.strip():
        student.branch = branch.strip()
        student.course = branch.strip()
    if division is not None and division.strip():
        student.division = division.strip()
    if passing_year is not None:
        student.passing_year = passing_year
        student.graduation_year = passing_year

    # 1. File Validation
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in [".pdf", ".docx"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid format. Only PDF and DOCX files are allowed.")

    contents = file.file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File size exceeds maximum 10MB limit.")

    file_hash = hashlib.md5(contents).hexdigest()

    # 2. Determine Version Number
    existing_resumes_count = db.query(Resume).filter(Resume.student_id == student.id).count()
    version_number = existing_resumes_count + 1

    # 3. Store File & Parse Content
    file_url = storage_adapter.upload_file(contents, file.filename, file_ext.replace(".", ""))
    parsed_report = resume_analysis_service.analyze_resume(contents, file.filename)

    # 4. Save New Version Record (Pending Review)
    db_resume = Resume(
        student_id=student.id,
        file_url=file_url,
        file_name=file.filename,
        file_type=file_ext.replace(".", ""),
        file_hash=file_hash,
        version_number=version_number,
        status="pending",
        is_active=False,
        parsed_data=parsed_report
    )
    db.add(db_resume)
    db.commit()
    db.refresh(db_resume)

    # 5. Log Activity & Notify Institute Admin
    log_activity(db, current_user.id, f"Uploaded Resume Version #{version_number} ({file.filename})")
    
    # Notify Institute Admin
    admin_profiles = db.query(InstituteAdmin).filter(InstituteAdmin.institute_id == student.institute_id).all()
    for ap in admin_profiles:
        notify_user(
            db, ap.user_id,
            "New Resume Pending Review 📄",
            f"Candidate {student.full_name} ({student.enrollment_number}) uploaded Resume Version #{version_number}."
        )

    return {
        "message": f"Resume Version #{version_number} uploaded successfully and sent for review.",
        "id": db_resume.id,
        "version_number": version_number,
        "status": "pending",
        "file_url": file_url,
        "parsed_score": parsed_report.get("overall_score", 75.0) if parsed_report else 75.0,
        "parsed_data": parsed_report
    }


@router.get("/resume", response_model=Dict[str, Any])
@router.get("/resumes", response_model=Dict[str, Any])
@router.get("/resume/active", response_model=Dict[str, Any])
@router.get("/resumes/active", response_model=Dict[str, Any])
@router.get("/resume/analyze", response_model=Dict[str, Any])
@router.get("/resumes/analyze", response_model=Dict[str, Any])
@router.get("/resume/analysis", response_model=Dict[str, Any])
@router.get("/resumes/analysis", response_model=Dict[str, Any])
def get_active_resume_analysis(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns the student's active resume and structured AI ATS analysis.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    active_resume = db.query(Resume).filter(Resume.student_id == student.id, Resume.is_active == True).first()
    if not active_resume:
        active_resume = db.query(Resume).filter(Resume.student_id == student.id).order_by(Resume.id.desc()).first()

    if not active_resume:
        return {
            "has_resume": False,
            "overall_score": 0.0,
            "parsed_data": None,
            "message": "No resume uploaded yet."
        }

    return {
        "has_resume": True,
        "id": active_resume.id,
        "version_number": active_resume.version_number,
        "file_name": active_resume.file_name,
        "file_url": active_resume.file_url,
        "status": active_resume.status,
        "is_active": active_resume.is_active,
        "review_rating": active_resume.review_rating or 4.0,
        "review_feedback": active_resume.review_feedback,
        "checklist": active_resume.checklist,
        "overall_score": active_resume.parsed_data.get("overall_score", 75.0) if active_resume.parsed_data else 75.0,
        "parsed_data": active_resume.parsed_data,
        "created_at": active_resume.created_at.strftime("%Y-%m-%d %H:%M")
    }


@router.post("/resume/analyze", response_model=Dict[str, Any])
@router.post("/resumes/analyze", response_model=Dict[str, Any])
def analyze_uploaded_file(
    file: UploadFile = File(...),
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Directly analyzes an uploaded resume file and returns AI ATS report.
    """
    return upload_resume(file=file, current_user=current_user, db=db)


@router.get("/resume/history", response_model=List[Dict[str, Any]])
@router.get("/resumes/history", response_model=List[Dict[str, Any]])
@router.get("/resume/versions", response_model=List[Dict[str, Any]])
@router.get("/resumes/versions", response_model=List[Dict[str, Any]])
def get_resume_history(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns complete version history for current student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        return []

    resumes = db.query(Resume).filter(Resume.student_id == student.id).order_by(Resume.version_number.desc()).all()
    result = []
    for r in resumes:
        result.append({
            "id": r.id,
            "version_number": r.version_number,
            "file_name": r.file_name,
            "file_url": r.file_url,
            "status": r.status,
            "is_active": r.is_active,
            "is_archived": r.is_archived,
            "review_rating": r.review_rating,
            "review_feedback": r.review_feedback,
            "checklist": r.checklist,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M")
        })
    return result


@router.delete("/resume/version/{version_id}", response_model=Dict[str, Any])
@router.delete("/resumes/version/{version_id}", response_model=Dict[str, Any])
def delete_resume_version(
    version_id: int,
    current_user: User = Depends(RoleChecker(["student", "institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Deletes a specific resume version record.
    Allows Students (for non-sole active resumes) and Institute/Super Admins to clean up resumes.
    """
    resume = db.query(Resume).filter(Resume.id == version_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume version not found.")

    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student or resume.student_id != student.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        if resume.is_active:
            total_resumes = db.query(Resume).filter(Resume.student_id == student.id).count()
            if total_resumes == 1:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete your only active resume. Upload a new version first.")

    was_active = resume.is_active
    student_id = resume.student_id
    version_num = resume.version_number

    db.delete(resume)
    db.commit()

    # If active resume was deleted, set latest remaining resume as active
    if was_active:
        remaining_latest = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.id.desc()).first()
        if remaining_latest:
            remaining_latest.is_active = True
            remaining_latest.status = "approved"
            db.commit()

    # Recalculate Candidate Verification Score
    try:
        calculate_verification_score(db, student_id, reason_event=f"Resume v{version_num} Deleted")
    except Exception:
        pass

    log_activity(db, current_user.id, f"Deleted Resume Version #{version_num}")
    return {"message": f"Resume Version #{version_num} deleted successfully."}


# ==========================================
# INSTITUTE ADMIN RESUME REVIEW APIS
# ==========================================

@router.get("/resume/pending", response_model=List[Dict[str, Any]])
@router.get("/resumes/pending", response_model=List[Dict[str, Any]])
def get_pending_resumes(
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Lists resumes pending institute admin review with student section/department metadata.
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
            "id": r.id,
            "student_id": r.student_id,
            "student_name": s.full_name if s else "Candidate",
            "enrollment_number": s.enrollment_number if s else "",
            "department": getattr(s, "department", "Computer Science"),
            "cgpa": getattr(s, "current_cgpa", 8.0),
            "file_name": r.file_name,
            "file_url": r.file_url,
            "version_number": r.version_number,
            "status": r.status,
            "is_active": r.is_active,
            "parsed_score": r.parsed_data.get("overall_score", 75.0) if r.parsed_data else 75.0,
            "uploaded_at": r.created_at.strftime("%Y-%m-%d %H:%M")
        })
    return result


@router.get("/resumes/all", response_model=List[Dict[str, Any]])
def get_all_institute_resumes(
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Lists all student resumes for the institute organized by section, department, and status.
    """
    query = db.query(Resume).join(Student)
    if current_user.role == "institute_admin":
        admin_profile = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_profile:
            query = query.filter(Student.institute_id == admin_profile.institute_id)

    resumes = query.order_by(Resume.id.desc()).all()
    result = []
    for r in resumes:
        s = db.query(Student).filter(Student.id == r.student_id).first()
        result.append({
            "id": r.id,
            "student_id": r.student_id,
            "student_name": s.full_name if s else "Candidate",
            "enrollment_number": s.enrollment_number if s else "",
            "department": getattr(s, "department", "Computer Science"),
            "cgpa": getattr(s, "current_cgpa", 8.0),
            "file_name": r.file_name,
            "file_url": r.file_url,
            "version_number": r.version_number,
            "status": r.status,
            "is_active": r.is_active,
            "parsed_score": r.parsed_data.get("overall_score", 75.0) if r.parsed_data else 75.0,
            "uploaded_at": r.created_at.strftime("%Y-%m-%d %H:%M")
        })
    return result


@router.post("/resume/review", response_model=Dict[str, Any])
@router.post("/resumes/review", response_model=Dict[str, Any])
def submit_resume_review(
    req: ResumeReviewSubmission,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin reviews resume with rating (1-5), checklist, detailed feedback, and status decision.
    If approved, marks version as active, archives old active version, and recalculates Candidate Verification Score.
    """
    resume = db.query(Resume).filter(Resume.id == req.resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume record not found.")

    resume.status = req.status
    resume.review_rating = req.review_rating
    resume.review_feedback = req.feedback_comments or ("Approved by administration" if req.status == "approved" else "Revision requested.")
    resume.checklist = req.checklist or {
        "formatting": True, "projects": True, "skills": True, "experience": True,
        "education": True, "links": True, "grammar": True, "overall_quality": True
    }

    if req.status == "approved":
        # Deactivate and archive all previous resumes for this student
        previous_resumes = db.query(Resume).filter(
            Resume.student_id == resume.student_id,
            Resume.id != resume.id
        ).all()
        for pr in previous_resumes:
            pr.is_active = False
            pr.is_archived = True

        resume.is_active = True
        resume.is_archived = False

    db.commit()

    # Recalculate Candidate Verification Score
    event_label = f"Resume Approved v{resume.version_number}" if req.status == "approved" else f"Resume Review ({req.status})"
    score = calculate_verification_score(db, resume.student_id, reason_event=event_label)

    # Trigger Gemini AI Career Profile Analysis & Recommendations Update
    try:
        from app.services.career_coach_service import analyze_student_profile
        analyze_student_profile(db, resume.student_id)
    except Exception as e:
        print("Gemini AI Career Coach analysis trigger fallback:", e)

    # Automated Workflow: Generate Skill Roadmaps from confirmed resume/CV
    if req.status == "approved":
        try:
            from app.services.learning_service import generate_roadmaps_from_approved_resume
            generate_roadmaps_from_approved_resume(db, resume.student_id, resume)
        except Exception as e:
            print("Automated resume roadmap generation trigger fallback:", e)

    # Notify student
    student = db.query(Student).filter(Student.id == resume.student_id).first()
    if student:
        title = "Resume Approved 🎉" if req.status == "approved" else "Resume Review Update 📄"
        msg = f"Your Resume Version #{resume.version_number} was marked as {req.status.replace('_', ' ')}. Rating: {req.review_rating}/5. Feedback: {resume.review_feedback}"
        notify_user(db, student.user_id, title, msg)
        log_activity(db, current_user.id, f"Reviewed Resume v{resume.version_number} for {student.full_name} ({req.status})")

    return {
        "message": f"Resume Version #{resume.version_number} review submitted successfully.",
        "status": req.status,
        "is_active": resume.is_active,
        "verification_score": score.overall_score,
        "badge": score.badge
    }


@router.patch("/resume/approve", response_model=Dict[str, Any])
@router.patch("/resumes/approve", response_model=Dict[str, Any])
def approve_resume(
    resume_id: int = Form(...),
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """Alias to approve resume."""
    req = ResumeReviewSubmission(resume_id=resume_id, status="approved", review_rating=5.0)
    return submit_resume_review(req, current_user, db)


@router.patch("/resume/reject", response_model=Dict[str, Any])
@router.patch("/resumes/reject", response_model=Dict[str, Any])
def reject_resume(
    resume_id: int = Form(...),
    feedback: str = Form("Revision requested"),
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """Alias to reject resume."""
    req = ResumeReviewSubmission(resume_id=resume_id, status="needs_revision", review_rating=2.5, feedback_comments=feedback)
    return submit_resume_review(req, current_user, db)
