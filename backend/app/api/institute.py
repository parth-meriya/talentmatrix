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
from app.schemas.student import StudentOut, StudentCreate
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

    # Email uniqueness check
    user_exists = db.query(User).filter(User.email == req.email).first()
    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account email '{req.email}' is already registered."
        )

    # Enrollment uniqueness check
    student_exists = db.query(Student).filter(Student.enrollment_number == req.enrollment_number).first()
    if student_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Enrollment number '{req.enrollment_number}' is already registered."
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
        full_name=req.full_name,
        current_cgpa=req.current_cgpa or 0.0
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
        enrollment_number = row.get("enrollment_number")
        full_name = row.get("full_name")
        cgpa_str = row.get("cgpa", "0.0")
        
        if not email or not enrollment_number or not full_name:
            errors.append(f"Row {idx+1}: Missing mandatory values (email, enrollment_number, or name).")
            continue
            
        # Check user uniqueness
        exists = db.query(User).filter(User.email == email).first()
        if exists:
            errors.append(f"Row {idx+1}: Account email '{email}' already registered.")
            continue

        # Check student enrollment uniqueness
        student_exists = db.query(Student).filter(Student.enrollment_number == enrollment_number).first()
        if student_exists:
            errors.append(f"Row {idx+1}: Enrollment number '{enrollment_number}' already registered.")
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
            full_name=full_name,
            current_cgpa=float(cgpa_str)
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
        "CGPA": s.current_cgpa,
        "Created At": s.created_at.strftime("%Y-%m-%d") if s.created_at else ""
    } for s in students]
    
    headers = ["Name", "Enrollment", "CGPA", "Created At"]
    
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
