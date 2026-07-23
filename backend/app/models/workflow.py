from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Float, Text, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship

class PlacementDrive(Base):
    __tablename__ = "placement_drives"
    
    id = Column(Integer, primary_key=True, index=True)
    institute_id = Column(Integer, ForeignKey("institutes.id", ondelete="CASCADE"), nullable=False, index=True)
    company_name = Column(String, nullable=False, index=True)
    company_logo_url = Column(String, nullable=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    role_title = Column(String, nullable=False)
    package_lpa = Column(Float, default=0.0)
    location = Column(String, nullable=True)
    employment_type = Column(String, default="Full-Time")  # Full-Time, Internship, FTE + Internship
    
    # Eligibility criteria
    min_cgpa = Column(Float, default=0.0)
    min_verification_score = Column(Float, default=0.0)
    min_assessment_score = Column(Float, default=0.0)
    passing_year = Column(Integer, nullable=True)
    eligible_departments = Column(JSON, nullable=True)  # List of department names
    skills_required = Column(JSON, nullable=True)  # List of required skills
    
    deadline = Column(DateTime, nullable=True)
    interview_dates = Column(String, nullable=True)
    offer_details = Column(Text, nullable=True)
    jd_url = Column(String, nullable=True)
    jd_file_name = Column(String, nullable=True)
    
    status = Column(String, default="active", index=True)  # active, closed, archived
    is_draft = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    institute = relationship("Institute")
    applications = relationship("PlacementApplication", back_populates="drive", cascade="all, delete-orphan")


class PlacementApplication(Base):
    __tablename__ = "placement_applications"
    
    id = Column(Integer, primary_key=True, index=True)
    drive_id = Column(Integer, ForeignKey("placement_drives.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Workflow Statuses: applied, under_review, shortlisted, interview_scheduled, interview_completed, selected, rejected, offer_released, offer_accepted, offer_declined
    status = Column(String, default="applied", index=True)
    interview_date = Column(DateTime, nullable=True)
    offer_letter_url = Column(String, nullable=True)
    joining_date = Column(DateTime, nullable=True)
    salary_offered = Column(Float, default=0.0)
    offer_accepted_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    applied_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    drive = relationship("PlacementDrive", back_populates="applications")
    student = relationship("Student")
    resume = relationship("Resume")
    interviews = relationship("Interview", back_populates="application", cascade="all, delete-orphan")


class Interview(Base):
    __tablename__ = "interviews"
    
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("placement_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    drive_id = Column(Integer, ForeignKey("placement_drives.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    
    interview_type = Column(String, default="Technical")  # Online, Offline, Technical, HR, Group Discussion
    meeting_link = Column(String, nullable=True)
    venue = Column(String, nullable=True)
    scheduled_at = Column(DateTime, nullable=False)
    instructions = Column(Text, nullable=True)
    status = Column(String, default="scheduled")  # scheduled, completed, cancelled
    feedback_comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    application = relationship("PlacementApplication", back_populates="interviews")
    drive = relationship("PlacementDrive")
    student = relationship("Student")


class ResumeReview(Base):
    __tablename__ = "resume_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    status = Column(String, default="pending", index=True)  # pending, approved, rejected
    feedback_comments = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    resume = relationship("Resume")
    student = relationship("Student")
    reviewer = relationship("User")


class VerificationScore(Base):
    __tablename__ = "verification_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    overall_score = Column(Float, default=0.0)
    confidence_score = Column(Float, default=0.0)
    resume_quality_score = Column(Float, default=0.0)
    profile_completion_score = Column(Float, default=0.0)
    assessment_score = Column(Float, default=0.0)
    project_quality_score = Column(Float, default=0.0)
    skills_score = Column(Float, default=0.0)
    
    readiness_status = Column(String, default="Needs Work", index=True)
    badge = Column(String, default="Incomplete Profile", index=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    student = relationship("Student")


class VerificationHistory(Base):
    __tablename__ = "verification_history"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    
    overall_score = Column(Float, default=0.0)
    resume_quality_score = Column(Float, default=0.0)
    profile_completion_score = Column(Float, default=0.0)
    projects_score = Column(Float, default=0.0)
    skills_score = Column(Float, default=0.0)
    assessment_score = Column(Float, default=0.0)
    badge = Column(String, default="Incomplete Profile")
    reason_event = Column(String, nullable=True)  # e.g., "Resume Approved v2", "Assessment Completed"
    recorded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student")
