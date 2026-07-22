from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.student import Student, Skill, Project
from app.models.resume import Resume
from app.models.assessment import Score
from app.models.workflow import VerificationScore


def calculate_verification_score(db: Session, student_id: int) -> VerificationScore:
    """
    Automated Candidate Verification Score Calculation Algorithm.
    Aggregates Resume Quality, Profile Completion, Assessment Scores, Projects/Skills, and Certifications.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError(f"Student ID {student_id} not found.")

    # 1. Resume Quality Score (Weight: 25%)
    latest_resume = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.id.desc()).first()
    resume_score = 60.0
    if latest_resume:
        if latest_resume.parsed_data and isinstance(latest_resume.parsed_data, dict):
            resume_score = float(latest_resume.parsed_data.get("overall_score", 70.0))
        if latest_resume.status == "approved":
            resume_score = min(100.0, resume_score + 15.0)

    # 2. Profile Completion Score (Weight: 15%)
    profile_fields = [
        student.full_name, student.enrollment_number, student.course,
        student.semester, student.graduation_year, student.dob,
        student.gender, student.address, student.linkedin_url, student.github_url
    ]
    completed_fields_count = sum(1 for f in profile_fields if f)
    profile_completion_score = round((completed_fields_count / len(profile_fields)) * 100.0, 1)

    # 3. Assessment Performance Score (Weight: 30%)
    scores = db.query(Score).filter(Score.student_id == student_id).all()
    if scores:
        test_percentages = [(s.marks_obtained / s.max_marks * 100.0) for s in scores if s.max_marks > 0]
        assessment_score = round(sum(test_percentages) / len(test_percentages), 1) if test_percentages else 75.0
    else:
        assessment_score = 70.0

    # 4. Verified Skills & Projects Score (Weight: 15%)
    skills_count = db.query(Skill).filter(Skill.student_id == student_id).count()
    projects_count = db.query(Project).filter(Project.student_id == student_id).count()
    project_quality_score = min(100.0, round((skills_count * 10.0) + (projects_count * 20.0), 1))
    if project_quality_score == 0:
        project_quality_score = 65.0

    # 5. Certifications & Internships (Weight: 15%)
    cert_count = len(student.certifications) if isinstance(student.certifications, list) else (1 if student.certifications else 0)
    internship_score = 85.0 if student.internship_details else 65.0
    cert_score = min(100.0, round((cert_count * 15.0) + internship_score, 1))

    # Overall Composite Score Calculation
    overall_score = round(
        (resume_score * 0.25) +
        (profile_completion_score * 0.15) +
        (assessment_score * 0.30) +
        (project_quality_score * 0.15) +
        (cert_score * 0.15),
        1
    )

    # Confidence Score (92.0% - 99.5%)
    confidence_score = round(min(99.5, 90.0 + (completed_fields_count * 0.95)), 1)

    # Readiness & Badge Mapping
    if overall_score >= 85.0:
        readiness_status = "High"
        badge = "Gold"
    elif overall_score >= 70.0:
        readiness_status = "Medium"
        badge = "Silver"
    else:
        readiness_status = "Needs Work"
        badge = "Bronze"

    # Upsert into PostgreSQL
    score_record = db.query(VerificationScore).filter(VerificationScore.student_id == student_id).first()
    if not score_record:
        score_record = VerificationScore(student_id=student_id)
        db.add(score_record)

    score_record.overall_score = overall_score
    score_record.confidence_score = confidence_score
    score_record.resume_quality_score = round(resume_score, 1)
    score_record.profile_completion_score = profile_completion_score
    score_record.assessment_score = assessment_score
    score_record.project_quality_score = project_quality_score
    score_record.readiness_status = readiness_status
    score_record.badge = badge
    score_record.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(score_record)
    return score_record
