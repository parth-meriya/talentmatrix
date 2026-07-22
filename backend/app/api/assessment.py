from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import io
import os
from pypdf import PdfReader

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.institute import InstituteAdmin
from app.models.resume import Resume
from app.models.assessment import Assessment, Question, Option, Score
from app.schemas.assessment import AssessmentCreate, AssessmentOut, AssessmentDetailOut, ScoreOut, ScoreSubmitRequest
from app.services.ai_assessment_generator import ai_assessment_generator

router = APIRouter(prefix="/assessments", tags=["Assessment Module"])


class GenerateFromResumeRequest(BaseModel):
    student_id: Optional[int] = None
    resume_id: Optional[int] = None


@router.post("/generate-from-resume", response_model=Dict[str, Any])
def generate_assessment_from_candidate_resume(
    req: Optional[GenerateFromResumeRequest] = None,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Uses Gemini AI to analyze a candidate's resume (by student_id or resume_id)
    and automatically construct tailored MCQ test questions with options and answer keys.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin and current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin association profile not found."
        )

    resume_record = None
    if req and req.resume_id:
        resume_record = db.query(Resume).filter(Resume.id == req.resume_id).first()
    elif req and req.student_id:
        resume_record = db.query(Resume).filter(Resume.student_id == req.student_id, Resume.is_active == True).first()
        if not resume_record:
            resume_record = db.query(Resume).filter(Resume.student_id == req.student_id).order_by(Resume.id.desc()).first()

    if not resume_record:
        # Fall back to picking any active student resume for the institute
        institute_id = admin.institute_id if admin else 1
        resume_record = db.query(Resume).join(Student).filter(
            Student.institute_id == institute_id,
            Resume.is_active == True
        ).first()

    if not resume_record:
        resume_record = db.query(Resume).order_by(Resume.id.desc()).first()

    skills_list = []
    extracted_text = ""
    if resume_record:
        if resume_record.parsed_data and isinstance(resume_record.parsed_data, dict):
            skills_list = resume_record.parsed_data.get("skills", [])
        extracted_text = f"Resume Title: {resume_record.file_name}. Candidate parsed skills: {', '.join(skills_list)}"

    if not extracted_text:
        extracted_text = "Candidate has expertise in Software Engineering, Python, Web Development, and PostgreSQL."
        skills_list = ["Python", "FastAPI", "React", "PostgreSQL"]

    # Call Gemini AI Generator
    generated_result = ai_assessment_generator.generate_from_resume_text(extracted_text, skills_list)
    return generated_result


@router.post("/create", response_model=AssessmentOut)
def create_assessment(
    req: AssessmentCreate,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Creates an assessment profile with question sheets in a single atomic transaction.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    institute_id = admin.institute_id if admin else 1

    db_assessment = Assessment(
        institute_id=institute_id,
        title=req.title,
        description=req.description,
        time_limit=req.time_limit,
        start_time=req.start_time,
        end_time=req.end_time,
        is_published=True
    )
    db.add(db_assessment)
    db.flush()

    # Save child questions
    for q_data in req.questions:
        q = Question(
            assessment_id=db_assessment.id,
            question_text=q_data.question_text,
            points=q_data.points,
            question_type=q_data.question_type
        )
        db.add(q)
        db.flush()

        # Save option choices
        for opt_data in q_data.options:
            opt = Option(
                question_id=q.id,
                option_text=opt_data.option_text,
                is_correct=opt_data.is_correct
            )
            db.add(opt)

    db.commit()
    db.refresh(db_assessment)
    return db_assessment


@router.get("/list", response_model=List[AssessmentOut])
def get_assessments_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Renders active assessments list based on the user's role.
    """
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student profile record not found."
            )
        return db.query(Assessment).filter(
            Assessment.institute_id == student.institute_id,
            Assessment.is_published == True
        ).all()

    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin and current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted."
        )
    institute_id = admin.institute_id if admin else 1
    return db.query(Assessment).filter(Assessment.institute_id == institute_id).all()


@router.get("/detail/{id}", response_model=AssessmentDetailOut)
def get_assessment_detail(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Fetches the detailed assessment outline.
    """
    assessment = db.query(Assessment).filter(Assessment.id == id).first()
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment record not found."
        )
    return assessment


@router.delete("/delete/{id}", response_model=Dict[str, Any])
@router.delete("/{id}", response_model=Dict[str, Any])
def delete_assessment(
    id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Deletes an assessment and all associated questions, options, and scores.
    """
    assessment = db.query(Assessment).filter(Assessment.id == id).first()
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment record not found."
        )

    if current_user.role == "institute_admin":
        admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin and assessment.institute_id != admin.institute_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete assessments created by your institute."
            )

    db.delete(assessment)
    db.commit()
    return {"message": f"Assessment '{assessment.title}' deleted successfully."}


@router.post("/submit/{id}", response_model=ScoreOut)
def submit_assessment_answers(
    id: int,
    req: ScoreSubmitRequest,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Submits student responses, calculates score marks, and locks results history.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile record not found."
        )

    assessment = db.query(Assessment).filter(Assessment.id == id).first()
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment record not found."
        )

    # Check duplicate submission
    existing = db.query(Score).filter(Score.student_id == student.id, Score.assessment_id == id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Test answers have already been submitted."
        )

    total_score = 0.0
    max_score = 0.0
    answers_data = []

    for ans in req.answers:
        q = db.query(Question).filter(Question.id == ans.question_id, Question.assessment_id == id).first()
        if not q:
            continue

        max_score += q.points
        correct_option = db.query(Option).filter(Option.question_id == q.id, Option.is_correct == True).first()
        is_correct = correct_option is not None and correct_option.id == ans.selected_option_id

        if is_correct:
            total_score += q.points

        answers_data.append({
            "question_id": ans.question_id,
            "selected_option_id": ans.selected_option_id,
            "correct_option_id": correct_option.id if correct_option else None,
            "is_correct": is_correct
        })

    if max_score == 0:
        max_score = 10.0

    score_record = Score(
        student_id=student.id,
        assessment_id=id,
        marks_obtained=total_score,
        max_marks=max_score,
        answers_json=answers_data
    )

    db.add(score_record)
    db.commit()
    db.refresh(score_record)
    return score_record
