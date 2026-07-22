from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.student import Student, Skill, Project
from app.models.resume import Resume
from app.models.assessment import Score
from app.models.workflow import VerificationScore, VerificationHistory


def calculate_verification_score(db: Session, student_id: int, reason_event: str = "System Automated Recalculation") -> VerificationScore:
    """
    Sprint 1 Candidate Verification Score Algorithm.
    Weights:
      - Resume Quality: 25%
      - Profile Completion: 20%
      - Projects: 20%
      - Skills: 15%
      - Assessments: 20%
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError(f"Student ID {student_id} not found.")

    # 1. Resume Quality Score (25%)
    # Prioritize active approved resume, fallback to latest resume upload
    active_resume = db.query(Resume).filter(Resume.student_id == student_id, Resume.is_active == True).first()
    if not active_resume:
        active_resume = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.id.desc()).first()

    resume_score = 50.0
    if active_resume:
        if active_resume.parsed_data and isinstance(active_resume.parsed_data, dict):
            resume_score = float(active_resume.parsed_data.get("overall_score", 70.0))
        elif active_resume.review_rating:
            resume_score = float(active_resume.review_rating * 20.0)

        if active_resume.status == "approved" and active_resume.is_active:
            resume_score = min(100.0, resume_score + 15.0)

    # 2. Profile Completion Score (20%)
    profile_fields = [
        student.full_name, student.enrollment_number, student.course,
        student.semester, student.graduation_year, student.dob,
        student.gender, student.address, student.city, student.linkedin_url, student.github_url
    ]
    completed_fields_count = sum(1 for f in profile_fields if f)
    profile_completion_score = round((completed_fields_count / len(profile_fields)) * 100.0, 1)

    # 3. Projects Score (20%)
    projects_count = db.query(Project).filter(Project.student_id == student_id).count()
    projects_score = min(100.0, round(projects_count * 25.0, 1))
    if projects_score == 0 and student.certifications:
        projects_score = 60.0
    elif projects_score == 0:
        projects_score = 45.0

    # 4. Skills Score (15%)
    skills_count = db.query(Skill).filter(Skill.student_id == student_id).count()
    skills_score = min(100.0, round(skills_count * 15.0, 1))
    if skills_score == 0:
        skills_score = 50.0

    # 5. Assessments Score (20%)
    scores = db.query(Score).filter(Score.student_id == student_id).all()
    if scores:
        test_percentages = [(s.marks_obtained / s.max_marks * 100.0) for s in scores if s.max_marks > 0]
        assessment_score = round(sum(test_percentages) / len(test_percentages), 1) if test_percentages else 75.0
    else:
        assessment_score = 60.0

    # Composite Overall Score Calculation
    overall_score = round(
        (resume_score * 0.25) +
        (profile_completion_score * 0.20) +
        (projects_score * 0.20) +
        (skills_score * 0.15) +
        (assessment_score * 0.20),
        1
    )

    # Confidence Score (90% - 99.5%)
    confidence_score = round(min(99.5, 90.0 + (completed_fields_count * 0.85)), 1)

    # Badge & Readiness Mapping
    if overall_score >= 95.0:
        readiness_status = "High"
        badge = "Elite Candidate"
    elif overall_score >= 85.0:
        readiness_status = "High"
        badge = "Placement Ready"
    elif overall_score >= 70.0:
        readiness_status = "Medium"
        badge = "Good Candidate"
    elif overall_score >= 50.0:
        readiness_status = "Needs Work"
        badge = "Needs Improvement"
    else:
        readiness_status = "Needs Work"
        badge = "Incomplete Profile"

    # Upsert VerificationScore
    score_record = db.query(VerificationScore).filter(VerificationScore.student_id == student_id).first()
    if not score_record:
        score_record = VerificationScore(student_id=student_id)
        db.add(score_record)

    score_record.overall_score = overall_score
    score_record.confidence_score = confidence_score
    score_record.resume_quality_score = round(resume_score, 1)
    score_record.profile_completion_score = profile_completion_score
    score_record.assessment_score = assessment_score
    score_record.project_quality_score = projects_score
    score_record.skills_score = skills_score
    score_record.readiness_status = readiness_status
    score_record.badge = badge
    score_record.updated_at = datetime.now(timezone.utc)

    # Log Snapshot in VerificationHistory
    history_entry = VerificationHistory(
        student_id=student_id,
        overall_score=overall_score,
        resume_quality_score=round(resume_score, 1),
        profile_completion_score=profile_completion_score,
        projects_score=projects_score,
        skills_score=skills_score,
        assessment_score=assessment_score,
        badge=badge,
        reason_event=reason_event
    )
    db.add(history_entry)

    db.commit()
    db.refresh(score_record)
    return score_record
