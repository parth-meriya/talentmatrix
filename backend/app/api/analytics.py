from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.institute import Institute, InstituteAdmin
from app.models.assessment import Assessment, Score
from app.models.log import AuditLog
from typing import Dict, Any

router = APIRouter(prefix="/analytics", tags=["Analytics Module"])

@router.get("/institute")
def get_institute_dashboard_analytics(
    current_user: User = Depends(RoleChecker(["institute_admin"])),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Returns student metrics, CGPA standing arrays, and assessment summaries.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin association profile not found."
        )
        
    institute_id = admin.institute_id
    
    student_count = db.query(Student).filter(Student.institute_id == institute_id).count()
    assessment_count = db.query(Assessment).filter(Assessment.institute_id == institute_id).count()
    
    # Calculate average CGPA
    from sqlalchemy import func
    avg_cgpa = db.query(func.avg(Student.current_cgpa)).filter(Student.institute_id == institute_id).scalar() or 0.0
    
    # CGPA distributions (9+, 8-9, 7-8, <7)
    cgpa_9 = db.query(Student).filter(Student.institute_id == institute_id, Student.current_cgpa >= 9.0).count()
    cgpa_8 = db.query(Student).filter(Student.institute_id == institute_id, Student.current_cgpa >= 8.0, Student.current_cgpa < 9.0).count()
    cgpa_7 = db.query(Student).filter(Student.institute_id == institute_id, Student.current_cgpa >= 7.0, Student.current_cgpa < 8.0).count()
    cgpa_low = db.query(Student).filter(Student.institute_id == institute_id, Student.current_cgpa < 7.0).count()
    
    return {
        "institute_name": admin.institute.name,
        "total_students": student_count,
        "total_assessments": assessment_count,
        "average_cgpa": round(avg_cgpa, 2),
        "cgpa_distribution": {
            "Excellent (9.0+)": cgpa_9,
            "Good (8.0-9.0)": cgpa_8,
            "Average (7.0-8.0)": cgpa_7,
            "Needs Improvement (<7.0)": cgpa_low
        }
    }

@router.get("/platform")
def get_platform_dashboard_analytics(
    current_user: User = Depends(RoleChecker(["super_admin"])),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Gathers general tenancy logs and active student registrations count.
    """
    institute_count = db.query(Institute).count()
    student_count = db.query(Student).count()
    audit_count = db.query(AuditLog).count()
    
    return {
        "total_institutes": institute_count,
        "total_students": student_count,
        "system_audit_logs": audit_count,
        "status": "healthy",
        "cpu_usage_mock": "24%",
        "memory_usage_mock": "48%"
    }
