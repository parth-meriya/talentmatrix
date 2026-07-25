from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import os

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.institute import InstituteAdmin
from app.models.resume import Resume
from app.models.assessment import Assessment, Question, Option, Score
from app.schemas.assessment import (
    AssessmentCreate, AssessmentOut, AssessmentDetailOut,
    ScoreOut, ScoreSubmitRequest, QuestionCreate
)
from app.services.ai_assessment_generator import ai_assessment_generator
from app.services.verification_engine import calculate_verification_score
from app.services.notification_service import notify_user, log_activity

router = APIRouter(prefix="/assessments", tags=["Assessment Module"])


class GenerateFromResumeRequest(BaseModel):
    custom_prompt: Optional[str] = None
    student_id: Optional[int] = None
    resume_id: Optional[int] = None
    num_questions: Optional[int] = None


@router.post("/generate-from-resume", response_model=Dict[str, Any])
def generate_assessment_from_candidate_resume(
    req: Optional[GenerateFromResumeRequest] = None,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Uses Gemini AI to analyze a custom prompt or candidate resume and automatically construct test questions.
    """
    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin and current_user.role != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Institute admin association profile not found.")

    resume_record = None
    if req and req.resume_id:
        resume_record = db.query(Resume).filter(Resume.id == req.resume_id).first()
    elif req and req.student_id:
        resume_record = db.query(Resume).filter(Resume.student_id == req.student_id, Resume.is_active == True).first()
        if not resume_record:
            resume_record = db.query(Resume).filter(Resume.student_id == req.student_id).order_by(Resume.id.desc()).first()

    skills_list = []
    extracted_text = ""
    if resume_record:
        if resume_record.parsed_data and isinstance(resume_record.parsed_data, dict):
            skills_list = resume_record.parsed_data.get("skills", [])
        extracted_text = f"Resume Title: {resume_record.file_name}. Candidate parsed skills: {', '.join(skills_list)}"

    custom_prompt_text = req.custom_prompt if req else None
    num_q = req.num_questions if req else None
    generated_result = ai_assessment_generator.generate_from_resume_text(
        resume_text=extracted_text,
        skills_list=skills_list,
        custom_prompt=custom_prompt_text,
        num_questions=num_q
    )
    return generated_result


class PracticeGenerateRequest(BaseModel):
    topic: str = "General Aptitude"
    num_questions: Optional[int] = 5

@router.post("/practice/generate", response_model=AssessmentDetailOut)
def generate_practice_assessment(
    req: PracticeGenerateRequest,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Allows students to generate an on-the-fly AI Practice assessment for self-learning.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    prompt_str = f"{req.topic} with {req.num_questions or 5} questions"
    generated = ai_assessment_generator.generate_from_resume_text(custom_prompt=prompt_str, num_questions=req.num_questions)

    assessment = Assessment(
        institute_id=student.institute_id,
        title=f"Practice: {generated.get('suggested_title', req.topic)}",
        description=generated.get('suggested_description', 'Self-practice assessment.'),
        category="Practice Test",
        time_limit=generated.get('suggested_time_limit', 15),
        is_published=True,
        is_practice=True,
        pass_cutoff_percentage=60.0,
        target_type="selected",
        target_student_ids=[student.id]
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    raw_questions = generated.get("questions", [])
    for q_data in raw_questions:
        q_obj = Question(
            assessment_id=assessment.id,
            question_text=q_data.get("question_text", "Sample Question"),
            points=q_data.get("points", 1),
            question_type="mcq",
            category="Aptitude",
            difficulty="Medium"
        )
        db.add(q_obj)
        db.commit()
        db.refresh(q_obj)

        for opt_text in q_data.get("options", []):
            is_corr = (opt_text == q_data.get("correct_answer"))
            opt_obj = Option(
                question_id=q_obj.id,
                option_text=opt_text,
                is_correct=is_corr
            )
            db.add(opt_obj)
        db.commit()

    db.refresh(assessment)
    return assessment


@router.post("/create", response_model=AssessmentOut)
def create_assessment(
    req: AssessmentCreate,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Institute Admin creates a new assessment (draft or published) and notifies assigned students.
    """
    institute_id = 1
    if current_user.role == "institute_admin":
        admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
        if admin:
            institute_id = admin.institute_id

    assessment = Assessment(
        institute_id=institute_id,
        title=req.title,
        description=req.description,
        category=req.category or "Technical",
        department=req.department,
        semester=req.semester,
        instructions=req.instructions,
        time_limit=req.time_limit,
        start_time=req.start_time,
        end_time=req.end_time,
        is_published=not req.is_draft,
        is_practice=req.is_practice,
        is_draft=req.is_draft,
        pass_cutoff_percentage=req.pass_cutoff_percentage,
        negative_marking=req.negative_marking,
        shuffle_questions=req.shuffle_questions,
        shuffle_options=req.shuffle_options,
        total_questions=len(req.questions),
        target_type=req.target_type,
        target_student_ids=req.target_student_ids
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    for q_data in req.questions:
        q_obj = Question(
            assessment_id=assessment.id,
            question_text=q_data.question_text,
            points=q_data.points,
            question_type=q_data.question_type,
            category=q_data.category or "General",
            difficulty=q_data.difficulty or "Medium",
            negative_marks=q_data.negative_marks,
            explanation=q_data.explanation,
            tags=q_data.tags
        )
        db.add(q_obj)
        db.commit()
        db.refresh(q_obj)

        for opt in q_data.options:
            opt_obj = Option(
                question_id=q_obj.id,
                option_text=opt.option_text,
                is_correct=opt.is_correct
            )
            db.add(opt_obj)
        db.commit()

    # Notify assigned students
    if not req.is_draft and assessment.is_published:
        students_query = db.query(Student).filter(Student.institute_id == institute_id, Student.is_active == True)
        if req.target_type == "selected" and req.target_student_ids:
            students_query = students_query.filter(Student.id.in_(req.target_student_ids))
        elif req.department:
            students_query = students_query.filter(Student.department == req.department)

        assigned_students = students_query.all()
        for st in assigned_students:
            notify_user(
                db, st.user_id,
                "New Assessment Assigned 📝",
                f"You have been assigned '{assessment.title}' ({assessment.category}). Duration: {assessment.time_limit} mins."
            )

    log_activity(db, current_user.id, f"Created Assessment '{assessment.title}'")
    db.refresh(assessment)
    return assessment


@router.get("/list", response_model=List[AssessmentOut])
def get_assessments_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Renders active assessments list based on user role and targeting rules.
    """
    if current_user.role == "student":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile record not found.")

        all_published = db.query(Assessment).filter(
            Assessment.institute_id == student.institute_id,
            Assessment.is_published == True,
            Assessment.is_archived == False
        ).all()

        filtered_tests = []
        for t in all_published:
            if t.target_type == "all" or not t.target_type:
                filtered_tests.append(t)
            elif t.target_type == "selected" and t.target_student_ids and student.id in t.target_student_ids:
                filtered_tests.append(t)
        return filtered_tests

    admin = db.query(InstituteAdmin).filter(InstituteAdmin.user_id == current_user.id).first()
    if not admin and current_user.role != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access restricted.")
    institute_id = admin.institute_id if admin else 1
    return db.query(Assessment).filter(Assessment.institute_id == institute_id, Assessment.is_archived == False).all()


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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment record not found.")
    return assessment


@router.delete("/{id}", response_model=Dict[str, Any])
def delete_assessment(
    id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Deletes an assessment and all associated questions and options.
    """
    assessment = db.query(Assessment).filter(Assessment.id == id).first()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment record not found.")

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
    Auto-evaluates assessment answers, computes score, percentage, correct/wrong count, rank & percentile,
    updates Candidate Verification Score, and sends real-time notifications.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile record not found.")

    assessment = db.query(Assessment).filter(Assessment.id == id).first()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment record not found.")

    existing = db.query(Score).filter(Score.student_id == student.id, Score.assessment_id == id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Test answers have already been submitted.")

    total_score = 0.0
    max_score = 0.0
    correct_cnt = 0
    wrong_cnt = 0
    skipped_cnt = 0
    answers_data = []

    questions = db.query(Question).filter(Question.assessment_id == id).all()
    q_map = {q.id: q for q in questions}

    submitted_q_ids = set()
    for ans in req.answers:
        submitted_q_ids.add(ans.question_id)
        q = q_map.get(ans.question_id)
        if not q:
            continue

        max_score += q.points
        correct_option = db.query(Option).filter(Option.question_id == q.id, Option.is_correct == True).first()
        is_correct = (correct_option is not None and correct_option.id == ans.selected_option_id)

        if ans.selected_option_id is None:
            skipped_cnt += 1
        elif is_correct:
            total_score += q.points
            correct_cnt += 1
        else:
            wrong_cnt += 1
            if q.negative_marks > 0:
                total_score -= q.negative_marks
            elif assessment.negative_marking > 0:
                total_score -= assessment.negative_marking

        answers_data.append({
            "question_id": ans.question_id,
            "selected_option_id": ans.selected_option_id,
            "correct_option_id": correct_option.id if correct_option else None,
            "is_correct": is_correct
        })

    # Account for unsubmitted questions
    for q in questions:
        if q.id not in submitted_q_ids:
            max_score += q.points
            skipped_cnt += 1

    if max_score == 0:
        max_score = 10.0

    total_score = max(0.0, total_score)
    score_pct = (total_score / max_score) * 100.0 if max_score > 0 else 0.0
    total_answered = correct_cnt + wrong_cnt
    accuracy_pct = (correct_cnt / total_answered * 100.0) if total_answered > 0 else 0.0

    # Calculate Rank & Percentile dynamically
    existing_scores = db.query(Score.marks_obtained).filter(Score.assessment_id == id).all()
    all_marks = [s[0] for s in existing_scores] + [total_score]
    all_marks.sort(reverse=True)

    rank = all_marks.index(total_score) + 1
    total_takers = len(all_marks)
    percentile = ((total_takers - rank) / total_takers * 100.0) if total_takers > 1 else 100.0

    score_record = Score(
        student_id=student.id,
        assessment_id=id,
        marks_obtained=total_score,
        max_marks=max_score,
        time_taken_seconds=req.time_taken_seconds or 0,
        correct_answers=correct_cnt,
        wrong_answers=wrong_cnt,
        skipped_questions=skipped_cnt,
        accuracy_percentage=accuracy_pct,
        rank=rank,
        percentile=percentile,
        answers_json=answers_data
    )
    db.add(score_record)
    db.commit()
    db.refresh(score_record)

    # 1. Update Verification Score automatically
    calculate_verification_score(db, student.id, reason_event=f"Assessment Completed: {assessment.title}")

    # 2. Log Activity & Send Notification
    log_activity(db, current_user.id, f"Completed Assessment '{assessment.title}' - Score: {score_pct:.1f}%")
    notify_user(
        db, current_user.id,
        "Assessment Result Published 📊",
        f"You scored {total_score:.1f}/{max_score:.1f} ({score_pct:.1f}%) on '{assessment.title}'. Rank: #{rank}, Accuracy: {accuracy_pct:.1f}%."
    )

    return score_record


@router.get("/results/student", response_model=List[Dict[str, Any]])
def get_student_assessment_results(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns full assessment attempt history and detailed analytics for the current student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile record not found.")

    scores = db.query(Score).filter(Score.student_id == student.id).order_by(Score.id.desc()).all()
    results = []
    for sc in scores:
        test = db.query(Assessment).filter(Assessment.id == sc.assessment_id).first()
        score_pct = (sc.marks_obtained / sc.max_marks * 100.0) if sc.max_marks > 0 else 0.0
        results.append({
            "id": sc.id,
            "assessment_id": sc.assessment_id,
            "title": test.title if test else "Assessment",
            "category": test.category if test else "Technical",
            "marks_obtained": sc.marks_obtained,
            "max_marks": sc.max_marks,
            "score_percentage": score_pct,
            "correct_answers": sc.correct_answers,
            "wrong_answers": sc.wrong_answers,
            "skipped_questions": sc.skipped_questions,
            "accuracy_percentage": sc.accuracy_percentage,
            "time_taken_seconds": sc.time_taken_seconds,
            "rank": sc.rank,
            "percentile": sc.percentile,
            "passed": score_pct >= (test.pass_cutoff_percentage if test else 60.0),
            "completed_at": sc.completed_at.strftime("%Y-%m-%d %H:%M")
        })
    return results


@router.get("/analytics/institute/{id}", response_model=Dict[str, Any])
def get_institute_assessment_analytics(
    id: int,
    current_user: User = Depends(RoleChecker(["institute_admin", "super_admin"])),
    db: Session = Depends(get_db)
):
    """
    Returns analytics breakdown for an assessment (highest score, average score, lowest score, top students, etc).
    """
    assessment = db.query(Assessment).filter(Assessment.id == id).first()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    scores = db.query(Score).filter(Score.assessment_id == id).all()
    if not scores:
        return {
            "title": assessment.title,
            "total_attempts": 0,
            "highest_score": 0,
            "average_score": 0,
            "lowest_score": 0,
            "pass_count": 0,
            "top_students": []
        }

    marks = [s.marks_obtained for s in scores]
    pass_cnt = sum(1 for s in scores if (s.marks_obtained / s.max_marks * 100.0) >= assessment.pass_cutoff_percentage)

    top_scores = db.query(Score).filter(Score.assessment_id == id).order_by(Score.marks_obtained.desc()).limit(5).all()
    top_students = []
    for sc in top_scores:
        st = db.query(Student).filter(Student.id == sc.student_id).first()
        top_students.append({
            "student_name": st.full_name if st else "Student",
            "enrollment_number": st.enrollment_number if st else "",
            "marks_obtained": sc.marks_obtained,
            "max_marks": sc.max_marks,
            "percentage": (sc.marks_obtained / sc.max_marks * 100.0) if sc.max_marks > 0 else 0.0
        })

    return {
        "title": assessment.title,
        "total_attempts": len(scores),
        "highest_score": max(marks),
        "average_score": round(sum(marks) / len(marks), 2),
        "lowest_score": min(marks),
        "pass_count": pass_cnt,
        "pass_percentage": round((pass_cnt / len(scores)) * 100.0, 1),
        "top_students": top_students
    }
