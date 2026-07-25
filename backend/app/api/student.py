from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student, Skill, Project
from app.models.assessment import Score
from app.schemas.student import StudentOut, StudentUpdate
from typing import List, Dict, Any

router = APIRouter(prefix="/students", tags=["Students Portal"])

@router.get("/profile", response_model=StudentOut)
def get_student_profile(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Fetches the profile details, projects, and skills lists for the logged-in student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )
    # Dynamically inject account email from User relation
    student.email = current_user.email
    return student

@router.put("/profile", response_model=StudentOut)
def update_student_profile(
    update_data: StudentUpdate,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Updates the student profile fields including Mobile Number and Email Address.
    """
    from sqlalchemy import func

    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )
    
    # 1. Update Email if provided
    if update_data.email and update_data.email.strip().lower() != current_user.email.lower():
        new_email = update_data.email.strip().lower()
        email_exists = db.query(User).filter(
            func.lower(User.email) == new_email,
            User.id != current_user.id
        ).first()
        if email_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email address '{update_data.email}' is already taken by another account."
            )
        current_user.email = new_email

    # 2. Update Phone Number if provided
    if update_data.phone_number is not None:
        student.phone_number = update_data.phone_number.strip() if update_data.phone_number else None

    if update_data.full_name is not None:
        student.full_name = update_data.full_name
    if update_data.enrollment_number is not None:
        student.enrollment_number = update_data.enrollment_number
    if update_data.roll_number is not None:
        student.roll_number = update_data.roll_number
    if update_data.branch is not None:
        student.branch = update_data.branch
        student.course = update_data.branch
    if update_data.division is not None:
        student.division = update_data.division
    if update_data.passing_year is not None:
        student.passing_year = update_data.passing_year
        student.graduation_year = update_data.passing_year
    if update_data.current_cgpa is not None:
        student.current_cgpa = update_data.current_cgpa
    if update_data.course is not None:
        student.course = update_data.course
    if update_data.graduation_year is not None:
        student.graduation_year = update_data.graduation_year
    if update_data.dob is not None:
        student.dob = update_data.dob
    if update_data.gender is not None:
        student.gender = update_data.gender
    if update_data.address is not None:
        student.address = update_data.address
    if update_data.city is not None:
        student.city = update_data.city
    if update_data.linkedin_url is not None:
        student.linkedin_url = update_data.linkedin_url
    if update_data.github_url is not None:
        student.github_url = update_data.github_url
        
    db.commit()
    db.refresh(student)
    student.email = current_user.email
    return student

@router.get("/recommendations")
def get_placement_recommendations(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Analyzes student skill gaps and CGPA standing to provide tailored job role recommendations.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )
        
    skills = [s.name.lower() for s in student.skills]
    cgpa = student.current_cgpa
    
    roles = []
    if "python" in skills or "typescript" in skills:
        roles.append("Software Developer")
    if "fastapi" in skills or "postgresql" in skills:
        roles.append("Backend Developer")
    if cgpa >= 9.0:
        roles.append("ML Researcher")
    if len(skills) > 3:
        roles.append("Full Stack Developer")
        
    if not roles:
        roles.append("Graduate Engineer Trainee")
        
    return {
        "student_name": student.full_name,
        "recommended_roles": roles,
        "cgpa_standing": "Excellent" if cgpa >= 9.0 else "Very Good" if cgpa >= 8.0 else "Average",
        "action_items": [
            "Strengthen core dynamic programming concept skills.",
            "Add verified Github repository links to existing projects.",
            "Complete assigned placement mock practice tests."
        ]
    }

@router.get("/scores")
def get_student_test_scores(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Lists the assessment results achieved by the student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )
        
    scores = db.query(Score).filter(Score.student_id == student.id).all()
    return [{
        "id": s.id,
        "assessment_id": s.assessment_id,
        "assessment_title": s.assessment.title,
        "marks_obtained": s.marks_obtained,
        "max_marks": s.max_marks,
        "percentage": (s.marks_obtained / s.max_marks) * 100 if s.max_marks > 0 else 0,
        "completed_at": s.completed_at.isoformat() if s.completed_at else None
    } for s in scores]
