from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
import os
import uuid
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.resume import Resume
from app.schemas.resume import ResumeOut
from app.services.resume_service import resume_analysis_service
from typing import List

router = APIRouter(prefix="/resumes", tags=["Resume Module"])

UPLOAD_DIR = "static/resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Accepts candidate PDF/DOCX file, saves it to static storage directory,
    and runs the AI analysis parser stubs.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )
        
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF and DOCX are allowed."
        )
        
    contents = await file.read()
    
    # Upload to Cloud Storage or Local fallback
    from app.storage.storage_adapter import storage_adapter
    file_url = storage_adapter.upload_file(contents, file.filename, file_ext.replace(".", ""))
    
    # Process CV using analysis stubs
    parsed_report = resume_analysis_service.analyze_resume(contents, file.filename)
    
    # Save record
    db_resume = Resume(
        student_id=student.id,
        file_url=file_url,
        file_name=file.filename,
        file_type=file_ext.replace(".", ""),
        parsed_data=parsed_report
    )
    db.add(db_resume)
    db.commit()
    db.refresh(db_resume)
    return db_resume

@router.get("/history", response_model=List[ResumeOut])
def get_resume_history(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns the uploaded resume history list for the student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )
        
    return db.query(Resume).filter(Resume.student_id == student.id).order_by(Resume.created_at.desc()).all()
