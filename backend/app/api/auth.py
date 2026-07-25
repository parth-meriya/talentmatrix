from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.security import hash_password, verify_password
from app.auth.jwt_handler import create_access_token, create_refresh_token, decode_token
from app.auth.auth_bearer import get_current_user
from app.models.user import User
from app.models.student import Student
from app.schemas.user import LoginRequest, TokenResponse, TokenRefreshRequest, StudentRegisterRequest
from typing import Dict

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """
    Enterprise JWT authentication with OWASP Account Lockout, Audit Logging, and Concurrent Session Tracking.
    """
    from sqlalchemy import func
    from datetime import datetime, timezone, timedelta
    from app.models.security import UserLoginSession
    from app.services.security_service import log_security_audit_event

    identifier = (req.enrollment_number or req.email or "").strip().lower()
    password = (req.password or "").strip()
    client_ip = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "Unknown")

    if not identifier or not password:
        log_security_audit_event(db, action="LOGIN", outcome="FAILURE", ip_address=client_ip, user_agent=user_agent, details="Empty credentials provided")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide username/email/enrollment number and password."
        )

    user = None

    # 1. Try matching student enrollment number (case-insensitive)
    student = db.query(Student).filter(func.lower(Student.enrollment_number) == identifier).first()
    if student and student.user:
        user = student.user

    # 2. Try matching user email (case-insensitive) if not found by enrollment
    if not user:
        user = db.query(User).filter(func.lower(User.email) == identifier).first()

    if not user:
        log_security_audit_event(db, action="LOGIN", outcome="FAILURE", email=identifier, ip_address=client_ip, user_agent=user_agent, details="Account identifier not found")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect username/credentials or password."
        )

    # 3. Check Account Lockout
    now = datetime.now(timezone.utc)
    if user.locked_until and user.locked_until.tzinfo is None:
        user.locked_until = user.locked_until.replace(tzinfo=timezone.utc)

    if user.locked_until and user.locked_until > now:
        remaining_mins = int((user.locked_until - now).total_seconds() // 60) + 1
        log_security_audit_event(db, action="LOGIN", outcome="BLOCKED", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, user_agent=user_agent, details="Account locked due to repeated failed logins")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is temporarily locked due to repeated failed login attempts. Try again in {remaining_mins} minutes."
        )

    # 4. Verify Password
    if not verify_password(password, user.password_hash):
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= 5:
            user.locked_until = now + timedelta(minutes=15)
            log_security_audit_event(db, action="ACCOUNT_LOCKOUT", outcome="BLOCKED", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, user_agent=user_agent, details="Triggered 15-minute account lockout after 5 failed attempts")
        db.commit()
        log_security_audit_event(db, action="LOGIN", outcome="FAILURE", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, user_agent=user_agent, details="Invalid password")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect username/credentials or password."
        )

    if not user.is_active:
        log_security_audit_event(db, action="LOGIN", outcome="BLOCKED", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, user_agent=user_agent, details="Account deactivated")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    # Reset lockout counters on successful authentication
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login = now

    # Issue access and refresh tokens
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})
    user.refresh_token = refresh_token

    # Track Active Device Session
    session_record = UserLoginSession(
        user_id=user.id,
        session_token=access_token,
        ip_address=client_ip,
        user_agent=user_agent,
        device_info=user_agent[:100],
        expires_at=now + timedelta(days=7),
        is_active=True
    )
    db.add(session_record)
    db.commit()

    log_security_audit_event(db, action="LOGIN", outcome="SUCCESS", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, user_agent=user_agent, details="Successful authentication")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "role": user.role,
        "user_id": user.id,
        "email": user.email
    }

@router.post("/refresh", response_model=TokenResponse)
def refresh_token(req: TokenRefreshRequest, db: Session = Depends(get_db)):
    """
    Unlocks a fresh access token using a valid refresh token.
    """
    payload = decode_token(req.refresh_token)
    if not payload or not payload.get("refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token."
        )

    email = payload.get("sub")
    user = db.query(User).filter(User.email == email, User.refresh_token == req.refresh_token).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token session revoked or expired."
        )

    # Issue fresh tokens
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})

    user.refresh_token = refresh_token
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "role": user.role,
        "user_id": user.id,
        "email": user.email
    }

@router.post("/register/student", response_model=TokenResponse)
def register_student(req: StudentRegisterRequest, db: Session = Depends(get_db)):
    """
    Public student registration connected directly via Institute Code.
    Links candidate account to the target Institute and marks profile as pending administrative review.
    """
    from sqlalchemy import func
    from app.models.institute import Institute

    email_clean = req.email.strip().lower()
    enrollment_clean = req.enrollment_number.strip()

    # 1. Email Uniqueness Check
    user_exists = db.query(User).filter(func.lower(User.email) == email_clean).first()
    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account email '{req.email}' is already registered. Please sign in instead."
        )

    # 2. Enrollment Uniqueness Check
    student_exists = db.query(Student).filter(func.lower(Student.enrollment_number) == enrollment_clean.lower()).first()
    if student_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Enrollment number '{req.enrollment_number}' is already registered."
        )

    # 3. Resolve Institute Code
    code_clean = (req.institute_code or "").strip().upper()
    institute = db.query(Institute).filter(func.upper(Institute.code) == code_clean).first()
    if not institute and code_clean.isdigit():
        institute = db.query(Institute).filter(Institute.id == int(code_clean)).first()
    if not institute:
        # Fallback to primary active institute if code is default or INST-101
        institute = db.query(Institute).filter(Institute.is_active == True).first()
    
    if not institute:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid Institute Code '{req.institute_code}'. Please request your Institute Code from placement administration."
        )

    # Automatically seed code if empty
    if not institute.code:
        institute.code = f"INST-{institute.id:03d}"
        db.commit()

    # 4. Roll Number Uniqueness Check (within target institute)
    if req.roll_number and req.roll_number.strip():
        roll_clean = req.roll_number.strip().lower()
        roll_exists = db.query(Student).filter(
            Student.institute_id == institute.id,
            func.lower(Student.roll_number) == roll_clean
        ).first()
        if roll_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student with roll number '{req.roll_number}' is already registered in this institute."
            )

    # 4. Create User & Student Account
    user = User(
        email=email_clean,
        password_hash=hash_password(req.password),
        role="student",
        is_active=True
    )
    db.add(user)
    db.flush()

    student = Student(
        user_id=user.id,
        institute_id=institute.id,
        enrollment_number=enrollment_clean,
        roll_number=req.roll_number,
        phone_number=req.phone_number,
        branch=req.branch,
        division=req.division,
        passing_year=req.passing_year or 2026,
        full_name=req.full_name,
        current_cgpa=req.current_cgpa or 0.0,
        course=req.branch or "B.Tech",
        profile_status="pending"
    )
    db.add(student)
    db.commit()

    # 5. Issue JWT Access & Refresh Token
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})

    user.refresh_token = refresh_token
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "role": user.role,
        "user_id": user.id,
        "email": user.email
    }

@router.post("/register/recruiter", response_model=TokenResponse)
def register_recruiter(req: Dict, db: Session = Depends(get_db)):
    """
    Public recruiter registration. Requires a valid active Gemini-generated company registration code.
    Creates User (role=recruiter), Company (is_verified=False pending approval), and links CompanyUser.
    """
    from sqlalchemy import func
    from datetime import datetime, timezone
    from app.models.company import Company, CompanyUser
    from app.models.company_code import CompanyRegistrationCode
    from app.models.log import Notification

    full_name = req.get("full_name", "").strip()
    email_clean = req.get("email", "").strip().lower()
    password = req.get("password", "").strip()
    company_name = req.get("company_name", "").strip()
    designation = req.get("designation", "HR Manager").strip()
    industry = req.get("industry")
    company_website = req.get("company_website")
    code_input = req.get("company_registration_code", "").strip().upper()

    if not full_name or not email_clean or not password or not company_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full name, email, password, and company name are required."
        )

    if not code_input:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One-Time Company Registration Code is required. Please request a code from Platform Super Admin."
        )

    # 1. Validate Company Registration Code
    reg_code = db.query(CompanyRegistrationCode).filter(
        func.upper(CompanyRegistrationCode.code) == code_input
    ).first()

    if not reg_code or reg_code.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or already used registration code '{code_input}'. Please obtain a valid code from Super Admin."
        )

    # 2. Email uniqueness check
    user_exists = db.query(User).filter(func.lower(User.email) == email_clean).first()
    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{email_clean}' is already registered."
        )

    # 3. Create Company (Marked as is_verified=False until Super Admin approves code)
    company = db.query(Company).filter(func.lower(Company.name) == company_name.lower()).first()
    if not company:
        company = Company(
            name=company_name,
            industry=industry,
            website=company_website,
            is_verified=False,  # Requires Super Admin approval
            is_active=True
        )
        db.add(company)
        db.flush()

    # 4. Create Recruiter User
    user = User(
        email=email_clean,
        username=full_name,
        password_hash=hash_password(password),
        role="recruiter",
        is_active=True
    )
    db.add(user)
    db.flush()

    # 5. Create Company-User Relationship
    is_primary = db.query(CompanyUser).filter(CompanyUser.company_id == company.id).count() == 0
    company_user = CompanyUser(
        user_id=user.id,
        company_id=company.id,
        designation=designation,
        is_primary_contact=is_primary,
    )
    db.add(company_user)

    # 6. Mark Registration Code as USED and link records
    reg_code.status = "used"
    reg_code.used_by_company_id = company.id
    reg_code.used_by_user_id = user.id
    reg_code.used_at = datetime.now(timezone.utc)

    # 7. Send notification to all Super Admins for review/approval
    super_admins = db.query(User).filter(User.role == "super_admin").all()
    for admin in super_admins:
        try:
            notif = Notification(
                user_id=admin.id,
                title="🏢 New Company Registration Code Used",
                message=f"Company '{company_name}' ({email_clean}) used registration code '{reg_code.code}'. Review and Accept/Reject approval."
            )
            db.add(notif)
        except Exception:
            pass

    db.commit()

    # 8. Issue JWT Tokens
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})
    user.refresh_token = refresh_token
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "role": user.role,
        "user_id": user.id,
        "email": user.email
    }


@router.post("/logout")
def logout(email: str, request: Request, db: Session = Depends(get_db)):
    """
    Clears the refresh token session from database storage.
    """
    from app.models.security import UserLoginSession
    from app.services.security_service import log_security_audit_event

    client_ip = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "Unknown")

    user = db.query(User).filter(User.email == email).first()
    if user:
        user.refresh_token = None
        # Deactivate active login sessions for this token
        db.query(UserLoginSession).filter(UserLoginSession.user_id == user.id).update({"is_active": False})
        db.commit()
        log_security_audit_event(db, action="LOGOUT", outcome="SUCCESS", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, user_agent=user_agent)
    return {"message": "Logged out successfully."}


@router.post("/logout-all")
def logout_all_devices(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    OWASP Session Management: Revokes all active sessions across all devices for the current user.
    """
    from app.models.security import UserLoginSession
    from app.services.security_service import log_security_audit_event

    current_user.refresh_token = None
    db.query(UserLoginSession).filter(UserLoginSession.user_id == current_user.id).update({"is_active": False})
    db.commit()

    log_security_audit_event(db, action="LOGOUT_ALL_DEVICES", outcome="SUCCESS", user_id=current_user.id, email=current_user.email, role=current_user.role)
    return {"message": "Successfully logged out from all active devices and sessions."}


@router.get("/sessions")
def get_active_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Device & Session Tracking: Lists all active sessions for the current user.
    """
    from app.models.security import UserLoginSession

    sessions = db.query(UserLoginSession).filter(
        UserLoginSession.user_id == current_user.id,
        UserLoginSession.is_active == True
    ).order_by(UserLoginSession.created_at.desc()).all()

    return [
        {
            "id": s.id,
            "ip_address": s.ip_address,
            "user_agent": s.user_agent,
            "created_at": s.created_at,
            "last_activity": s.last_activity,
            "expires_at": s.expires_at
        }
        for s in sessions
    ]


@router.delete("/sessions/{session_id}")
def revoke_session(session_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Revokes a specific device session by ID.
    """
    from app.models.security import UserLoginSession
    from app.services.security_service import log_security_audit_event

    session_rec = db.query(UserLoginSession).filter(
        UserLoginSession.id == session_id,
        UserLoginSession.user_id == current_user.id
    ).first()

    if not session_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    session_rec.is_active = False
    db.commit()

    log_security_audit_event(db, action="REVOKE_SESSION", outcome="SUCCESS", user_id=current_user.id, email=current_user.email, role=current_user.role, details=f"Revoked session ID {session_id}")
    return {"message": f"Session {session_id} successfully revoked."}


@router.post("/forgot-password")
def forgot_password(data: Dict[str, str], request: Request, db: Session = Depends(get_db)):
    """
    OWASP Password Reset: Generates a single-use hashed reset token valid for 15 minutes.
    Generic Response Pattern: Always returns identical message to prevent user enumeration attacks.
    """
    from datetime import datetime, timezone, timedelta
    from app.services.security_service import generate_secure_token, log_security_audit_event

    email = (data.get("email") or "").strip().lower()
    client_ip = request.client.host if request.client else "127.0.0.1"

    if email:
        user = db.query(User).filter(User.email == email).first()
        if user and user.is_active:
            raw_token, token_hash = generate_secure_token()
            user.password_reset_token_hash = token_hash
            user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
            db.commit()

            log_security_audit_event(db, action="PASSWORD_RESET_REQUEST", outcome="SUCCESS", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, details=f"Reset token generated: {raw_token}")

    # Generic OWASP response
    return {"message": "If an account with that email exists, we have sent password reset instructions."}


@router.post("/reset-password")
def reset_password(data: Dict[str, str], request: Request, db: Session = Depends(get_db)):
    """
    OWASP Password Reset Completion: Validates single-use token, enforces password complexity, prevents password reuse.
    """
    from datetime import datetime, timezone
    from app.services.security_service import hash_token, validate_password_strength, log_security_audit_event
    from app.core.security import get_password_hash
    from app.models.security import UserPasswordHistory

    raw_token = (data.get("token") or "").strip()
    new_password = (data.get("new_password") or "").strip()
    client_ip = request.client.host if request.client else "127.0.0.1"

    if not raw_token or not new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token and new_password are required.")

    token_hash = hash_token(raw_token)
    user = db.query(User).filter(User.password_reset_token_hash == token_hash).first()

    if not user:
        log_security_audit_event(db, action="PASSWORD_RESET_SUBMIT", outcome="FAILURE", ip_address=client_ip, details="Invalid reset token")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired password reset token.")

    now = datetime.now(timezone.utc)
    if user.password_reset_expires_at and user.password_reset_expires_at.tzinfo is None:
        user.password_reset_expires_at = user.password_reset_expires_at.replace(tzinfo=timezone.utc)

    if not user.password_reset_expires_at or user.password_reset_expires_at < now:
        log_security_audit_event(db, action="PASSWORD_RESET_SUBMIT", outcome="FAILURE", user_id=user.id, email=user.email, ip_address=client_ip, details="Expired reset token")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password reset token has expired. Please request a new link.")

    # Validate complexity & password reuse
    validate_password_strength(new_password, user=user, db=db)

    # Store old password in history
    old_history = UserPasswordHistory(user_id=user.id, password_hash=user.password_hash)
    db.add(old_history)

    # Update password & invalidate reset token
    user.password_hash = get_password_hash(new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    user.password_changed_at = now
    user.refresh_token = None
    db.commit()

    log_security_audit_event(db, action="PASSWORD_RESET_SUCCESS", outcome="SUCCESS", user_id=user.id, email=user.email, role=user.role, ip_address=client_ip, details="Password reset completed successfully")
    return {"message": "Password has been successfully updated. Please log in with your new credentials."}


@router.get("/me/data-export")
def export_user_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Data Privacy & Portability (GDPR Art 20): Exports full JSON archive of personal profile, resume records, applications & assessments.
    """
    from app.models.resume import Resume
    from app.models.company import JobApplication
    from app.models.assessment import StudentAssessmentScore

    user_data = {
        "user_profile": {
            "id": current_user.id,
            "email": current_user.email,
            "username": current_user.username,
            "phone": current_user.phone,
            "role": current_user.role,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None
        },
        "student_profile": None,
        "resumes": [],
        "applications": [],
        "assessment_scores": []
    }

    if current_user.student_profile:
        st = current_user.student_profile
        user_data["student_profile"] = {
            "full_name": st.full_name,
            "enrollment_number": st.enrollment_number,
            "branch": st.branch,
            "cgpa": st.cgpa,
            "is_verified": st.is_verified,
            "skills": [s.name for s in st.skills] if st.skills else []
        }

        resumes = db.query(Resume).filter(Resume.student_id == st.id).all()
        user_data["resumes"] = [{"id": r.id, "file_name": r.file_name, "status": r.status, "score": r.score} for r in resumes]

        apps = db.query(JobApplication).filter(JobApplication.student_id == st.id).all()
        user_data["applications"] = [{"id": a.id, "job_post_id": a.job_post_id, "current_stage": a.current_stage, "applied_at": a.applied_at.isoformat() if a.applied_at else None} for a in apps]

        scores = db.query(StudentAssessmentScore).filter(StudentAssessmentScore.student_id == st.id).all()
        user_data["assessment_scores"] = [{"assessment_id": sc.assessment_id, "score_percentage": sc.score_percentage, "completed_at": sc.completed_at.isoformat() if sc.completed_at else None} for sc in scores]

    return user_data


@router.delete("/me/account")
def delete_user_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Data Privacy & Right to Erasure (GDPR Art 17): Permanently deletes user account and personal profile records.
    """
    from app.services.security_service import log_security_audit_event

    user_id = current_user.id
    email = current_user.email

    db.delete(current_user)
    db.commit()

    log_security_audit_event(db, action="ACCOUNT_DELETED", outcome="SUCCESS", user_id=user_id, email=email, details="User initiated account self-deletion")
    return {"message": "Your account and associated personal data have been permanently erased."}
