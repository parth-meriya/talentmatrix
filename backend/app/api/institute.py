from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session
import csv
import io
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.auth.security import hash_password
from app.models.user import User
from app.models.student import Student
from app.models.institute import InstituteAdmin
from app.schemas.student import StudentOut, StudentCreate, StudentUpdate
from app.utils.report_generator import generate_csv_report, generate_excel_report
from typing import List, Dict, Any

router = APIRouter(prefix="/institutes", tags=["Institutes Dashboard"])

@router.post("/students/create", response_model=StudentOut)
def create_single_student(
    req: StudentCreate,
    current_user: User = Depends(RoleChecker(["institute_admin"])),
    db: Session = Depends(get_db)
):
    """
    Registers a single student candidate profile directly into the institute tenant.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin association profile not found."
        )

    from sqlalchemy import func

    email_clean = req.email.strip().lower()
    enrollment_clean = req.enrollment_number.strip()

    # 1. Email uniqueness check (case-insensitive)
    user_exists = db.query(User).filter(func.lower(User.email) == email_clean).first()
    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student account with email '{req.email}' already exists in the system."
        )

    # 2. Enrollment uniqueness check (case-insensitive)
    student_exists = db.query(Student).filter(func.lower(Student.enrollment_number) == enrollment_clean.lower()).first()
    if student_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student with enrollment number '{req.enrollment_number}' already exists in the system."
        )

    # 3. Roll Number uniqueness check (within same institute) if provided
    if req.roll_number and req.roll_number.strip():
        roll_clean = req.roll_number.strip().lower()
        roll_exists = db.query(Student).filter(
            Student.institute_id == admin.institute_id,
            func.lower(Student.roll_number) == roll_clean
        ).first()
        if roll_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student with roll number '{req.roll_number}' already exists in this institute."
            )

    db_user = User(
        email=req.email,
        password_hash=hash_password(req.password),
        role="student"
    )
    db.add(db_user)
    db.flush()

    db_student = Student(
        user_id=db_user.id,
        institute_id=admin.institute_id,
        enrollment_number=req.enrollment_number,
        roll_number=req.roll_number,
        phone_number=req.phone_number,
        branch=req.branch,
        division=req.division,
        passing_year=req.passing_year or req.graduation_year,
        full_name=req.full_name,
        current_cgpa=req.current_cgpa or 0.0,
        course=req.course or req.branch,
        graduation_year=req.passing_year or req.graduation_year
    )
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student

@router.post("/students/import")
async def import_students_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(RoleChecker(["institute_admin"])),
    db: Session = Depends(get_db)
):
    """
    Accepts student enrollment details upload as CSV and registers accounts inside a transaction.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin association profile not found."
        )
        
    contents = await file.read()
    try:
        decoded = contents.decode('utf-8')
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid text encoding. CSV must be UTF-8 encoded."
        )

    csv_file = io.StringIO(decoded)
    reader = csv.DictReader(csv_file)
    
    imported_count = 0
    errors = []
    
    # Iterate CSV row records
    for idx, row in enumerate(reader):
        email = row.get("email")
        password = row.get("password", "StudentPass123!")
        enrollment_number = row.get("enrollment_number") or row.get("enrollment")
        roll_number = row.get("roll_number") or row.get("roll_no") or row.get("roll")
        branch = row.get("branch") or row.get("department") or row.get("course")
        division = row.get("division") or row.get("div")
        phone_number = row.get("phone_number") or row.get("mobile_number") or row.get("mobile") or row.get("phone") or row.get("mo_number") or row.get("contact")
        passing_year_str = row.get("passing_year") or row.get("graduation_year") or row.get("year")
        full_name = row.get("full_name") or row.get("name")
        cgpa_str = row.get("cgpa", "0.0")

        passing_year = int(passing_year_str) if passing_year_str and passing_year_str.isdigit() else None
        
        if not email or not enrollment_number or not full_name:
            errors.append(f"Row {idx+1}: Missing mandatory values (email, enrollment_number, or name).")
            continue
            
        email_clean = email.strip().lower()
        enrollment_clean = enrollment_number.strip().lower()

        # Check user email uniqueness (case-insensitive)
        exists = db.query(User).filter(func.lower(User.email) == email_clean).first()
        if exists:
            errors.append(f"Row {idx+1}: Account email '{email}' already registered. Skipped duplicate creation.")
            continue

        # Check student enrollment uniqueness (case-insensitive)
        student_exists = db.query(Student).filter(func.lower(Student.enrollment_number) == enrollment_clean).first()
        if student_exists:
            errors.append(f"Row {idx+1}: Enrollment number '{enrollment_number}' already registered. Skipped duplicate creation.")
            continue

        # Check roll number uniqueness within institute if provided
        if roll_number and roll_number.strip():
            roll_clean = roll_number.strip().lower()
            roll_exists = db.query(Student).filter(
                Student.institute_id == admin.institute_id,
                func.lower(Student.roll_number) == roll_clean
            ).first()
            if roll_exists:
                errors.append(f"Row {idx+1}: Roll number '{roll_number}' already registered in this institute. Skipped duplicate creation.")
                continue
            
        # Register User instance
        db_user = User(
            email=email,
            password_hash=hash_password(password),
            role="student"
        )
        db.add(db_user)
        db.flush()
        
        # Register Student Profile
        db_student = Student(
            user_id=db_user.id,
            institute_id=admin.institute_id,
            enrollment_number=enrollment_number,
            roll_number=roll_number,
            phone_number=phone_number,
            branch=branch,
            division=division,
            passing_year=passing_year,
            full_name=full_name,
            current_cgpa=float(cgpa_str),
            course=branch,
            graduation_year=passing_year
        )
        db.add(db_student)
        imported_count += 1
        
    db.commit()
    return {
        "status": "success",
        "imported_count": imported_count,
        "errors": errors
    }

@router.get("/students", response_model=List[StudentOut])
def get_institute_students(
    current_user: User = Depends(RoleChecker(["institute_admin"])),
    db: Session = Depends(get_db)
):
    """
    Renders roster of students registered under the admin's institute.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin association profile not found."
        )
        
    return db.query(Student).filter(Student.institute_id == admin.institute_id).all()

@router.get("/reports/download")
def download_student_report(
    format: str = "csv",
    current_user: User = Depends(RoleChecker(["institute_admin"])),
    db: Session = Depends(get_db)
):
    """
    Generates placement student profiles lists as CSV or Excel sheets downloads.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin association profile not found."
        )
        
    students = db.query(Student).filter(Student.institute_id == admin.institute_id).all()
    
    data = [{
        "Name": s.full_name,
        "Enrollment": s.enrollment_number,
        "Roll No": s.roll_number or "N/A",
        "Branch": s.branch or s.course or "N/A",
        "Division": s.division or "N/A",
        "Passing Year": s.passing_year or s.graduation_year or "N/A",
        "CGPA": s.current_cgpa,
        "Created At": s.created_at.strftime("%Y-%m-%d") if s.created_at else ""
    } for s in students]
    
    headers = ["Name", "Enrollment", "Roll No", "Branch", "Division", "Passing Year", "CGPA", "Created At"]
    
    if format.lower() == "excel":
        file_bytes = generate_excel_report(data, headers, sheet_name="Student Records")
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = f"Students_{admin.institute.name.replace(' ', '_')}.xlsx"
    else:
        file_bytes = generate_csv_report(data, headers)
        media_type = "text/csv"
        filename = f"Students_{admin.institute.name.replace(' ', '_')}.csv"
        
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.put("/students/{student_id}", response_model=Dict[str, Any])
@router.put("/student/{student_id}", response_model=Dict[str, Any])
def update_student_profile(
    student_id: int,
    req: StudentUpdate,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Updates student candidate profile parameters (Name, Enrollment Number, Roll No, Branch, Div, Passing Year, CGPA).
    Recalculates Candidate Verification Score and updates audit history.
    """
    student = db.query(Student).filter((Student.id == student_id) | (Student.user_id == student_id)).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student candidate profile not found.")

    if current_user.role == "institute_admin":
        admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if not admin or student.institute_id != admin.institute_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied for this student record.")

    if req.full_name is not None: student.full_name = req.full_name
    if req.enrollment_number is not None: student.enrollment_number = req.enrollment_number
    if req.roll_number is not None: student.roll_number = req.roll_number
    if req.branch is not None: student.branch = req.branch; student.course = req.branch
    if req.division is not None: student.division = req.division
    if req.passing_year is not None: student.passing_year = req.passing_year; student.graduation_year = req.passing_year
    if req.current_cgpa is not None: student.current_cgpa = req.current_cgpa
    if req.course is not None: student.course = req.course
    if req.semester is not None: student.semester = req.semester
    if req.graduation_year is not None: student.graduation_year = req.graduation_year
    if req.dob is not None: student.dob = req.dob
    if req.gender is not None: student.gender = req.gender
    if req.address is not None: student.address = req.address
    if req.city is not None: student.city = req.city
    if req.linkedin_url is not None: student.linkedin_url = req.linkedin_url
    if req.github_url is not None: student.github_url = req.github_url
    if req.password and req.password.strip():
        student.user.password_hash = hash_password(req.password.strip())

    if req.department_name:
        dept = db.query(Department).filter(
            Department.institute_id == student.institute_id,
            Department.name == req.department_name.strip()
        ).first()
        if not dept:
            dept = Department(institute_id=student.institute_id, name=req.department_name.strip())
            db.add(dept)
            db.commit()
            db.refresh(dept)
        student.department_id = dept.id
    elif req.department_id is not None:
        student.department_id = req.department_id

    db.commit()

    # Recalculate Candidate Verification Score
    try:
        from app.services.verification_engine import calculate_verification_score
        calculate_verification_score(db, student.id, reason_event="Profile Updated by Administration")
    except Exception:
        pass

    return {
        "message": f"Student profile for {student.full_name} updated successfully.",
        "student_id": student.id,
        "full_name": student.full_name,
        "enrollment_number": student.enrollment_number,
        "current_cgpa": student.current_cgpa,
        "course": student.course
    }
