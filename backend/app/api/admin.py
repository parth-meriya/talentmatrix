from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.auth.security import hash_password
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.log import AuditLog, Notification
from app.schemas.institute import InstituteCreate, InstituteOut, InstituteUpdate
from app.schemas.company_schema import CompanyVerificationUpdateRequest
from typing import List, Dict, Any, Optional

router = APIRouter(prefix="/admin", tags=["Super Admin Module"])

@router.post("/institutes", response_model=InstituteOut)
def create_new_institute(
    req: InstituteCreate,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Creates a new educational institute and registers its primary administrator.
    """
    if req.domain:
        exists = db.query(Institute).filter(Institute.domain == req.domain).first()
        if exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Institute domain is already registered."
            )
        
    admin_exists = db.query(User).filter(User.email == req.admin_email).first()
    if admin_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator email is already associated with another account."
        )
        
    code_val = (getattr(req, "code", None) or "").strip().upper() or None
    if code_val:
        if db.query(Institute).filter(Institute.code == code_val).first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Institute code '{code_val}' is already in use.")

    # Create Institute profile
    inst = Institute(
        name=req.name,
        domain=req.domain,
        address=req.address,
        code=code_val,
    )
    db.add(inst)
    db.flush()
    if not inst.code:
        inst.code = f"INST-{inst.id:03d}"
    
    # Create Admin User credentials
    admin_user = User(
        email=req.admin_email,
        password_hash=hash_password(req.admin_password),
        role="institute_admin"
    )
    db.add(admin_user)
    db.flush()
    
    # Create Admin Profile Details
    admin_profile = InstituteAdmin(
        user_id=admin_user.id,
        institute_id=inst.id,
        full_name=req.admin_name,
        phone=req.admin_phone
    )
    db.add(admin_profile)
    
    # Record Platform Audit Log
    log = AuditLog(
        user_id=current_user.id,
        action="create_institute",
        entity_name="institutes",
        entity_id=inst.id,
        details=f"Created new institute entity: {req.name}"
    )
    db.add(log)
    
    db.commit()
    db.refresh(inst)
    return inst

@router.get("/institutes")
def get_all_institutes(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Renders list of all registered colleges and campuses with admin info and phone number.
    """
    institutes = db.query(Institute).all()
    result = []
    for inst in institutes:
        admin_prof = db.query(InstituteAdmin).filter(InstituteAdmin.institute_id == inst.id).first()
        admin_user = db.query(User).filter(User.id == admin_prof.user_id).first() if admin_prof else None
        
        result.append({
            "id": inst.id,
            "name": inst.name,
            "code": inst.code or f"INST-{inst.id:03d}",
            "domain": inst.domain,
            "website": inst.website,
            "address": inst.address,
            "city": inst.city,
            "state": inst.state,
            "country": inst.country,
            "logo_url": inst.logo_url,
            "subscription_status": inst.subscription_status or "active",
            "is_active": inst.is_active,
            "admin_name": admin_prof.full_name if admin_prof else None,
            "admin_email": admin_user.email if admin_user else None,
            "admin_phone": admin_prof.phone if admin_prof else None,
            "created_at": inst.created_at.isoformat() if inst.created_at else None,
        })
    return result

@router.put("/institutes/{institute_id}")
def update_institute_info(
    institute_id: int,
    req: InstituteUpdate,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Updates an educational institute entity and its primary administrator info.
    """
    inst = db.query(Institute).filter(Institute.id == institute_id).first()
    if not inst:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Institute entity not found."
        )

    # Check domain uniqueness if updating domain
    if req.domain and req.domain.strip() and req.domain.strip() != inst.domain:
        domain_exists = db.query(Institute).filter(
            Institute.domain == req.domain.strip(),
            Institute.id != institute_id
        ).first()
        if domain_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Domain '{req.domain}' is already registered by another institute."
            )
        inst.domain = req.domain.strip()

    # Check institute code uniqueness if updating code
    if req.code and req.code.strip() and req.code.strip() != inst.code:
        code_exists = db.query(Institute).filter(
            Institute.code == req.code.strip().upper(),
            Institute.id != institute_id
        ).first()
        if code_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Institute code '{req.code}' is already assigned to another campus."
            )
        inst.code = req.code.strip().upper()

    if req.name is not None:
        inst.name = req.name.strip()
    if req.website is not None:
        inst.website = req.website.strip()
    if req.address is not None:
        inst.address = req.address.strip()
    if req.city is not None:
        inst.city = req.city.strip()
    if req.state is not None:
        inst.state = req.state.strip()
    if req.country is not None:
        inst.country = req.country.strip()
    if req.subscription_status is not None:
        inst.subscription_status = req.subscription_status

    # Admin info updates
    admin_prof = db.query(InstituteAdmin).filter(InstituteAdmin.institute_id == inst.id).first()
    if admin_prof:
        if req.admin_name is not None:
            admin_prof.full_name = req.admin_name.strip()
        if req.admin_phone is not None:
            admin_prof.phone = req.admin_phone.strip()
        admin_user = db.query(User).filter(User.id == admin_prof.user_id).first()
        if admin_user:
            if req.admin_email and req.admin_email.strip().lower() != admin_user.email.lower():
                new_email = req.admin_email.strip().lower()
                email_exists = db.query(User).filter(
                    User.email == new_email,
                    User.id != admin_user.id
                ).first()
                if email_exists:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Admin email '{req.admin_email}' is already taken."
                    )
                admin_user.email = new_email
            if req.admin_password and req.admin_password.strip():
                admin_user.password_hash = hash_password(req.admin_password.strip())

    # Log audit
    log = AuditLog(
        user_id=current_user.id,
        action="update_institute",
        entity_name="institutes",
        entity_id=inst.id,
        details=f"Updated institute info for '{inst.name}' (ID: {inst.id})"
    )
    db.add(log)

    db.commit()
    db.refresh(inst)

    return {
        "status": "success",
        "message": f"Institute '{inst.name}' updated successfully.",
        "institute_id": inst.id
    }

@router.get("/logs")
def get_system_logs(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Lists system audit logs for administrative platform reviews.
    """
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100).all()
    return [{
        "id": l.id,
        "action": l.action,
        "details": l.details,
        "timestamp": l.timestamp.isoformat() if l.timestamp else None
    } for l in logs]


# ==========================================
# COMPANY REGISTRATION CODE MANAGEMENT
# ==========================================

@router.post("/company-codes/generate")
def generate_company_code(
    payload: Dict[str, Any] = None,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Super Admin generates a one-time company registration code using Gemini AI.
    """
    from app.models.company_code import CompanyRegistrationCode
    from app.services.recruitment_ai_service import generate_ai_company_registration_code

    target_company = payload.get("target_company") if payload else None
    
    # Generate code using Gemini AI (with retries for uniqueness)
    code_str = generate_ai_company_registration_code(target_company)
    existing = db.query(CompanyRegistrationCode).filter(CompanyRegistrationCode.code == code_str).first()
    if existing:
        # Append unique random suffix
        import secrets
        code_str = f"{code_str}-{secrets.randbelow(99)}"

    reg_code = CompanyRegistrationCode(
        code=code_str,
        target_company_name=target_company,
        status="active",
        created_by_admin_id=current_user.id
    )
    db.add(reg_code)
    
    log = AuditLog(
        user_id=current_user.id,
        action="generate_company_code",
        entity_name="company_registration_codes",
        details=f"Generated one-time code '{code_str}' for target company '{target_company or 'General'}'"
    )
    db.add(log)
    
    db.commit()
    db.refresh(reg_code)
    
    return {
        "message": "Company registration code generated successfully via Gemini AI",
        "id": reg_code.id,
        "code": reg_code.code,
        "target_company_name": reg_code.target_company_name,
        "status": reg_code.status,
        "created_at": reg_code.created_at.isoformat() if reg_code.created_at else None
    }


@router.get("/company-codes")
def list_company_codes(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Lists all generated company registration codes, their usage status, and pending approval notifications.
    """
    from app.models.company_code import CompanyRegistrationCode
    from app.models.company import Company

    codes = db.query(CompanyRegistrationCode).order_by(CompanyRegistrationCode.created_at.desc()).all()
    
    result = []
    pending_count = 0
    for c in codes:
        if c.status == "used":
            pending_count += 1
            
        company_name = None
        company_logo = None
        recruiter_email = None
        
        if c.used_by_company_id:
            comp = db.query(Company).filter(Company.id == c.used_by_company_id).first()
            if comp:
                company_name = comp.name
                company_logo = comp.logo_url
                
        if c.used_by_user_id:
            u = db.query(User).filter(User.id == c.used_by_user_id).first()
            if u:
                recruiter_email = u.email

        result.append({
            "id": c.id,
            "code": c.code,
            "target_company_name": c.target_company_name,
            "status": c.status,
            "used_by_company_id": c.used_by_company_id,
            "used_by_company_name": company_name,
            "used_by_company_logo": company_logo,
            "used_by_user_id": c.used_by_user_id,
            "used_by_user_email": recruiter_email,
            "used_at": c.used_at.isoformat() if c.used_at else None,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })
        
    return {
        "codes": result,
        "pending_approval_count": pending_count,
        "total_codes": len(codes)
    }


@router.post("/company-codes/{code_id}/approve")
def approve_company_code(
    code_id: int,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Super Admin approves a company registration that used a code.
    Verifies the Company profile and notifies the recruiter.
    """
    from app.models.company_code import CompanyRegistrationCode
    from app.models.company import Company
    from app.models.log import Notification

    c = db.query(CompanyRegistrationCode).filter(CompanyRegistrationCode.id == code_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Registration code not found")
        
    c.status = "approved"
    
    if c.used_by_company_id:
        comp = db.query(Company).filter(Company.id == c.used_by_company_id).first()
        if comp:
            comp.is_verified = True
            comp.verification_status = "verified"
            comp.verified_at = datetime.now(timezone.utc)
            comp.verified_by_user_id = current_user.id
            comp.is_active = True
            
    if c.used_by_user_id:
        u = db.query(User).filter(User.id == c.used_by_user_id).first()
        if u:
            u.is_active = True
            # Notify recruiter
            try:
                notif = Notification(
                    user_id=u.id,
                    title="Company Registration Approved 🎉",
                    message="Your company profile and recruiter account have been verified and approved by Super Admin. You can now post jobs and access talent."
                )
                db.add(notif)
            except Exception:
                pass
                
    log = AuditLog(
        user_id=current_user.id,
        action="approve_company_code",
        entity_name="company_registration_codes",
        entity_id=c.id,
        details=f"Super Admin approved company registration for code '{c.code}'"
    )
    db.add(log)
    
    db.commit()
    return {"message": f"Company registration code '{c.code}' successfully APPROVED.", "code_id": c.id}


@router.post("/company-codes/{code_id}/reject")
def reject_company_code(
    code_id: int,
    payload: Dict[str, Any] = None,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Super Admin rejects a company registration that used a code.
    Deactivates the Company profile and sends rejection feedback.
    """
    from app.models.company_code import CompanyRegistrationCode
    from app.models.company import Company
    from app.models.log import Notification

    reason = payload.get("reason", "Verification credentials rejected by Super Admin") if payload else "Verification credentials rejected by Super Admin"

    c = db.query(CompanyRegistrationCode).filter(CompanyRegistrationCode.id == code_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Registration code not found")
        
    c.status = "rejected"
    
    if c.used_by_company_id:
        comp = db.query(Company).filter(Company.id == c.used_by_company_id).first()
        if comp:
            comp.is_verified = False
            comp.verification_status = "rejected"
            comp.verification_notes = reason
            comp.is_active = False
            
    if c.used_by_user_id:
        u = db.query(User).filter(User.id == c.used_by_user_id).first()
        if u:
            try:
                notif = Notification(
                    user_id=u.id,
                    title="Company Registration Status",
                    message=f"Your company registration was not approved: {reason}"
                )
                db.add(notif)
            except Exception:
                pass
                
    log = AuditLog(
        user_id=current_user.id,
        action="reject_company_code",
        entity_name="company_registration_codes",
        entity_id=c.id,
        details=f"Super Admin rejected company registration for code '{c.code}'. Reason: {reason}"
    )
    db.add(log)
    
    db.commit()
    return {"message": f"Company registration code '{c.code}' set to REJECTED.", "code_id": c.id}


@router.post("/cleanup-duplicates")
def cleanup_database_duplicates(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Scans the database and cleans up any existing duplicate skills, duplicate student records, or duplicate user accounts.
    """
    from app.models.student import Student, Skill
    from app.models.company import JobApplication
    from app.models.resume import Resume

    # 1. Deduplicate Skills (Same student_id + same name)
    all_skills = db.query(Skill).all()
    seen_skills = set()
    deleted_skills_count = 0

    for skill in all_skills:
        key = (skill.student_id, (skill.name or "").strip().lower())
        if key in seen_skills:
            db.delete(skill)
            deleted_skills_count += 1
        else:
            seen_skills.add(key)

    # 2. Deduplicate Students (Same enrollment_number)
    students = db.query(Student).order_by(Student.id.asc()).all()
    seen_enrollments = {}
    deleted_students_count = 0

    for student in students:
        if not student.enrollment_number:
            continue
        en_key = student.enrollment_number.strip().lower()
        if en_key in seen_enrollments:
            original_student_id = seen_enrollments[en_key]
            db.query(JobApplication).filter(JobApplication.student_id == student.id).update(
                {JobApplication.student_id: original_student_id}, synchronize_session=False
            )
            db.query(Resume).filter(Resume.student_id == student.id).update(
                {Resume.student_id: original_student_id}, synchronize_session=False
            )
            db.query(Skill).filter(Skill.student_id == student.id).update(
                {Skill.student_id: original_student_id}, synchronize_session=False
            )
            db.delete(student)
            deleted_students_count += 1
        else:
            seen_enrollments[en_key] = student.id

    # 3. Deduplicate Users (Same email)
    users = db.query(User).order_by(User.id.asc()).all()
    seen_emails = {}
    deleted_users_count = 0

    for user in users:
        if not user.email:
            continue
        email_key = user.email.strip().lower()
        if email_key in seen_emails:
            original_user_id = seen_emails[email_key]
            st = db.query(Student).filter(Student.user_id == user.id).first()
            if st:
                orig_st = db.query(Student).filter(Student.user_id == original_user_id).first()
                if not orig_st:
                    st.user_id = original_user_id
                else:
                    db.delete(st)
            db.delete(user)
            deleted_users_count += 1
        else:
            seen_emails[email_key] = user.id

    db.commit()

    return {
        "message": "Database duplicate cleanup completed successfully",
        "deleted_skills_count": deleted_skills_count,
        "deleted_student_profiles_count": deleted_students_count,
        "deleted_user_accounts_count": deleted_users_count
    }


# ==========================================
# GLOBAL CROSS-INSTITUTE STUDENT LOOKUP
# ==========================================

@router.get("/students/search")
def search_global_students(
    q: Optional[str] = None,
    institute_id: Optional[int] = None,
    current_user: User = Depends(RoleChecker(["super_admin", "institute_admin"])),
    db: Session = Depends(get_db)
):
    """
    Search students across any registered institute/college in the system by Name, Enrollment No, Roll No, Email, or College Name.
    Returns complete student info along with their associated college name & institute code.
    """
    from app.models.student import Student
    from app.models.institute import Institute, InstituteAdmin
    from sqlalchemy import or_

    query = db.query(Student).outerjoin(User, Student.user_id == User.id).outerjoin(Institute, Student.institute_id == Institute.id)

    user_institute_id = None
    if current_user.role == "institute_admin":
        admin_prof = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin_prof:
            user_institute_id = admin_prof.institute_id

    if institute_id:
        query = query.filter(Student.institute_id == institute_id)

    if q and q.strip():
        search_term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Student.full_name.ilike(search_term),
                Student.enrollment_number.ilike(search_term),
                Student.roll_number.ilike(search_term),
                Student.branch.ilike(search_term),
                Student.course.ilike(search_term),
                Student.phone_number.ilike(search_term),
                User.email.ilike(search_term),
                Institute.name.ilike(search_term),
                Institute.code.ilike(search_term),
            )
        )

    students = query.order_by(Student.full_name.asc()).limit(100).all()

    result = []
    for s in students:
        u = db.query(User).filter(User.id == s.user_id).first()
        inst = db.query(Institute).filter(Institute.id == s.institute_id).first() if s.institute_id else None

        # Data Privacy Restriction: Full data only for Super Admin or Home Institute Admin
        is_owner_or_superadmin = (current_user.role == "super_admin") or (user_institute_id and user_institute_id == s.institute_id)

        student_data = {
            "student_id": s.id,
            "full_name": s.full_name,
            "enrollment_number": s.enrollment_number,
            "institute_id": inst.id if inst else None,
            "institute_name": inst.name if inst else "Unassigned College",
            "institute_code": inst.code if inst else (f"INST-{inst.id:03d}" if inst else "N/A"),
            "institute_logo": inst.logo_url if inst else None,
        }

        if is_owner_or_superadmin:
            student_data.update({
                "user_id": s.user_id,
                "roll_number": s.roll_number,
                "email": u.email if u else "",
                "branch": s.branch,
                "passing_year": s.passing_year or s.graduation_year,
                "current_cgpa": s.current_cgpa,
                "profile_status": s.profile_status or "pending",
                "institute_domain": inst.domain if inst else None,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            })
        else:
            # Masked/restricted fields for cross-institute lookup privacy
            student_data.update({
                "roll_number": "Restricted",
                "email": "• Protected (Cross-Institute Search) •",
                "branch": s.branch or "Restricted",
                "passing_year": s.passing_year or s.graduation_year,
                "current_cgpa": None,
                "profile_status": "Registered",
            })

        result.append(student_data)

    return {
        "query": q,
        "total_results": len(result),
        "students": result
    }


# ==========================================
# MODULE 32: SYSTEM AUDIT LOGS
# ==========================================

@router.get("/audit-logs/system")
def get_system_audit_logs(
    action: Optional[str] = None,
    user_role: Optional[str] = None,
    limit: int = 100,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Module 32 System Audit: Track every action (Who, When, What, Old Value, New Value, IP, Browser, Device).
    """
    from app.models.enterprise import SystemAuditLog

    query = db.query(SystemAuditLog)
    if action:
        query = query.filter(SystemAuditLog.action.ilike(f"%{action}%"))
    if user_role:
        query = query.filter(SystemAuditLog.user_role == user_role)

    logs = query.order_by(SystemAuditLog.timestamp.desc()).limit(limit).all()
    return logs


@router.get("/audit-logs/export")
def export_system_audit_logs(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    from app.models.enterprise import SystemAuditLog
    from fastapi import Response

    logs = db.query(SystemAuditLog).order_by(SystemAuditLog.timestamp.desc()).limit(500).all()
    csv_lines = ["ID,User Email,User Role,Action,Resource Type,Resource ID,IP Address,Timestamp"]
    for l in logs:
        csv_lines.append(f"{l.id},{l.user_email},{l.user_role},{l.action},{l.resource_type},{l.resource_id},{l.ip_address},{l.timestamp}")

    csv_data = "\n".join(csv_lines)
    return Response(content=csv_data, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=system_audit_logs.csv"})


# ==========================================
# COMPANY VERIFICATION & GOVERNANCE (SPRINT 4)
# ==========================================

@router.get("/companies")
def list_all_companies_admin(
    verification_status: Optional[str] = None,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """Super Admin list of all registered companies with verification status, docs count, and team count."""
    from app.models.company import Company, CompanyUser, JobPost
    from app.models.enterprise import CompanyDocument
    from app.services.company_service import get_effective_verification_status

    companies = db.query(Company).order_by(Company.id.desc()).all()
    out = []
    for c in companies:
        eff_status = get_effective_verification_status(c)
        if verification_status and eff_status != verification_status.strip().lower():
            continue
        members = db.query(CompanyUser).filter(CompanyUser.company_id == c.id).all()
        primary = next((m for m in members if m.is_primary_contact), members[0] if members else None)
        primary_user = db.query(User).filter(User.id == primary.user_id).first() if primary else None
        docs = db.query(CompanyDocument).filter(CompanyDocument.company_id == c.id).all()
        jobs_count = db.query(JobPost).filter(JobPost.company_id == c.id).count()
        out.append({
            "id": c.id,
            "name": c.name,
            "logo_url": c.logo_url,
            "website": c.website,
            "industry": c.industry,
            "company_size": c.company_size,
            "headquarters_city": c.headquarters_city,
            "contact_email": c.contact_email or (primary_user.email if primary_user else None),
            "contact_phone": c.contact_phone,
            "is_verified": bool(c.is_verified),
            "verification_status": eff_status,
            "verification_notes": c.verification_notes,
            "is_active": bool(c.is_active),
            "team_count": len(members),
            "documents_count": len(docs),
            "documents": [
                {"id": d.id, "title": d.title, "document_type": d.document_type, "file_url": d.file_url, "version": d.version}
                for d in docs
            ],
            "jobs_count": jobs_count,
            "primary_recruiter_email": primary_user.email if primary_user else None,
            "verified_at": c.verified_at.isoformat() if c.verified_at else None,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })
    return {"companies": out, "total": len(out)}


@router.patch("/companies/{company_id}/verification")
def update_company_verification_status(
    company_id: int,
    req: CompanyVerificationUpdateRequest,
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
):
    """Super Admin transitions a company between pending, under_review, verified, rejected, or suspended."""
    from app.models.company import Company, CompanyUser
    from app.models.enterprise import SystemAuditLog
    from app.services.company_service import VALID_VERIFICATION_STATUSES

    new_status = (req.verification_status or "").strip().lower()
    if new_status not in VALID_VERIFICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid verification status '{new_status}'. Allowed: {sorted(VALID_VERIFICATION_STATUSES)}"
        )

    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    old_status = company.verification_status or ("verified" if company.is_verified else "pending")
    company.verification_status = new_status
    company.verification_notes = req.verification_notes

    if new_status == "verified":
        company.is_verified = True
        company.is_active = True
        company.verified_at = datetime.now(timezone.utc)
        company.verified_by_user_id = current_user.id
    elif new_status == "suspended":
        company.is_verified = False
        company.is_active = False
    elif new_status == "rejected":
        company.is_verified = False
        company.is_active = True
    else:
        company.is_verified = False
        company.is_active = True

    db.add(AuditLog(
        user_id=current_user.id,
        action="update_company_verification",
        entity_name="companies",
        entity_id=company.id,
        details=f"Company '{company.name}' verification: {old_status} -> {new_status}"
    ))
    db.add(SystemAuditLog(
        user_id=current_user.id,
        user_email=current_user.email,
        user_role=current_user.role,
        action="COMPANY_VERIFICATION_UPDATED",
        resource_type="Company",
        resource_id=company.id,
        old_value={"verification_status": old_status},
        new_value={"verification_status": new_status, "notes": req.verification_notes},
    ))

    # Notify all company team members
    members = db.query(CompanyUser).filter(CompanyUser.company_id == company.id).all()
    for m in members:
        db.add(Notification(
            user_id=m.user_id,
            title=f"Company Verification Status: {new_status.replace('_', ' ').title()}",
            message=f"{company.name} verification status updated to '{new_status}'. {req.verification_notes or ''}".strip()
        ))

    db.commit()
    return {
        "message": f"Company '{company.name}' updated to '{new_status}'.",
        "company_id": company.id,
        "verification_status": company.verification_status,
        "is_verified": company.is_verified,
        "is_active": company.is_active,
    }




