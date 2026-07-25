from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Dict, Any, Optional

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user
from app.models.user import User
from app.models.student import Student
from app.models.company import Company, JobPost, JobApplication
from app.models.assessment import Assessment
from app.models.resume import Resume

router = APIRouter(prefix="/search", tags=["Enterprise Global Search"])


@router.get("/global", response_model=Dict[str, Any])
def global_enterprise_search(
    q: str = Query(..., min_length=1, description="Search term across all platform entities"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 31 Enterprise Search: Searches Students, Companies, Jobs, Applications, Assessments, Resumes.
    """
    term = f"%{q.strip()}%"

    from app.models.institute import Institute

    # 1. Search Students
    students = db.query(Student, Institute.name.label("institute_name")).outerjoin(
        Institute, Student.institute_id == Institute.id
    ).filter(
        or_(
            Student.full_name.ilike(term),
            Student.enrollment_number.ilike(term),
            Student.branch.ilike(term),
            Student.phone_number.ilike(term)
        )
    ).limit(10).all()

    student_results = []
    for s, inst_name in students:
        c_name = inst_name or "TalentMatrix Institute"
        e_no = s.enrollment_number or "N/A"
        student_results.append({
            "id": s.id,
            "title": s.full_name,
            "enrollment_number": e_no,
            "college_name": c_name,
            "subtitle": f"Enrollment No: {e_no} • College: {c_name}",
            "type": "student",
            "url": "/institute/students" if current_user.role in ["institute_admin", "super_admin"] else "/recruiter/candidates/compare"
        })

    # 2. Search Companies & Jobs
    companies = db.query(Company).filter(Company.name.ilike(term)).limit(5).all()
    company_results = [
        {"id": c.id, "title": c.name, "subtitle": c.industry or "Corporate Partner", "type": "company", "url": "/recruiter/profile"}
        for c in companies
    ]

    jobs = db.query(JobPost).filter(
        or_(
            JobPost.title.ilike(term),
            JobPost.role_type.ilike(term),
            JobPost.location.ilike(term)
        )
    ).limit(10).all()
    job_results = [
        {"id": j.id, "title": j.title, "subtitle": f"{j.role_type} • {j.location or 'Remote'}", "type": "job", "url": f"/recruiter/jobs/{j.id}" if current_user.role == "recruiter" else "/student/jobs"}
        for j in jobs
    ]

    # 3. Search Assessments
    assessments = db.query(Assessment).filter(
        or_(
            Assessment.title.ilike(term),
            Assessment.category.ilike(term)
        )
    ).limit(10).all()
    assessment_results = [
        {"id": a.id, "title": a.title, "subtitle": f"Category: {a.category}", "type": "assessment", "url": "/student/tests" if current_user.role == "student" else "/institute/assessments"}
        for a in assessments
    ]

    # 4. Search Resumes
    resumes = db.query(Resume).filter(Resume.file_name.ilike(term)).limit(5).all()
    resume_results = [
        {"id": r.id, "title": r.file_name, "subtitle": f"Status: {r.status}", "type": "resume", "url": "/institute/resumes"}
        for r in resumes
    ]

    total_results = len(student_results) + len(company_results) + len(job_results) + len(assessment_results) + len(resume_results)

    return {
        "query": q,
        "total_results": total_results,
        "results": {
            "students": student_results,
            "companies": company_results,
            "jobs": job_results,
            "assessments": assessment_results,
            "resumes": resume_results
        }
    }
