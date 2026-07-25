from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.security import hash_password, verify_password
from app.auth.jwt_handler import create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.models.student import Student
from app.schemas.user import LoginRequest, TokenResponse, TokenRefreshRequest, StudentRegisterRequest
from typing import Dict

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """
    JWT authentication.
    Supports flexible login by email or student enrollment number (case-insensitive & trimmed).
    """
    from sqlalchemy import func

    identifier = (req.enrollment_number or req.email or "").strip().lower()
    password = (req.password or "").strip()

    if not identifier or not password:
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

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect username/credentials or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    # Issue access and refresh tokens
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})

    # Persist refresh token session in database
    user.refresh_token = refresh_token
    db.commit()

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
def logout(email: str, db: Session = Depends(get_db)):
    """
    Clears the refresh token session from database storage.
    """
    user = db.query(User).filter(User.email == email).first()
    if user:
        user.refresh_token = None
        db.commit()
    return {"message": "Logged out successfully."}
