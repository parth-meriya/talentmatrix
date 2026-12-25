from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Float, Text, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    logo_url = Column(String, nullable=True)
    website = Column(String, nullable=True)
    industry = Column(String, nullable=True, index=True)  # IT, Finance, Healthcare, Manufacturing, etc.
    headquarters_city = Column(String, nullable=True)
    headquarters_state = Column(String, nullable=True)
    headquarters_country = Column(String, nullable=True, default="India")
    description = Column(Text, nullable=True)
    company_size = Column(String, nullable=True)  # 1-50, 51-200, 201-500, 501-1000, 1000+
    founded_year = Column(Integer, nullable=True)
    linkedin_url = Column(String, nullable=True)
    contact_email = Column(String, nullable=True)
    contact_phone = Column(String, nullable=True)

    is_verified = Column(Boolean, default=False)
    verification_status = Column(String, default="pending", index=True)  # pending, under_review, verified, rejected, suspended
    verification_notes = Column(Text, nullable=True)
    verified_at = Column(DateTime, nullable=True)
    verified_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    partner_institute_ids = Column(JSON, nullable=True)  # List of institute IDs this company partners with

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    users = relationship("CompanyUser", back_populates="company", cascade="all, delete-orphan")
    job_posts = relationship("JobPost", back_populates="company", cascade="all, delete-orphan")


class CompanyUser(Base):
    __tablename__ = "company_users"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    company_role = Column(String, default="company_admin", index=True)  # company_admin, hiring_manager, interviewer
    designation = Column(String, nullable=True)  # HR Manager, Technical Recruiter, CTO, etc.
    department = Column(String, nullable=True)
    is_primary_contact = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    joined_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", backref="company_profile")
    company = relationship("Company", back_populates="users")


class JobPost(Base):
    __tablename__ = "job_posts"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    role_type = Column(String, default="Full-Time", index=True)  # Full-Time, Internship, Contract, Part-Time
    department = Column(String, nullable=True)
    location = Column(String, nullable=True)
    is_remote = Column(Boolean, default=False)

    salary_min = Column(Float, nullable=True)  # In LPA
    salary_max = Column(Float, nullable=True)
    currency = Column(String, default="INR")
    stipend_amount = Column(Float, nullable=True)  # For internships

    # Eligibility
    skills_required = Column(JSON, nullable=True)  # ["Python", "React", "SQL"]
    preferred_skills = Column(JSON, nullable=True)
    experience_requirements = Column(Text, nullable=True)
    education_requirements = Column(Text, nullable=True)
    work_mode = Column(String, default="onsite")  # remote, hybrid, onsite
    vacancies = Column(Integer, default=1)
    min_cgpa = Column(Float, default=0.0)
    min_experience_years = Column(Integer, default=0)
    eligible_branches = Column(JSON, nullable=True)  # ["CSE", "IT", "ECE"]
    eligible_passing_years = Column(JSON, nullable=True)  # [2025, 2026]

    application_deadline = Column(DateTime, nullable=True)
    
    # Status management
    status = Column(String, default="published", index=True)  # draft, published (alias active), paused, closed, archived
    is_featured = Column(Boolean, default=False)
    views_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    company = relationship("Company", back_populates="job_posts")
    created_by = relationship("User")
    applications = relationship("JobApplication", back_populates="job_post", cascade="all, delete-orphan")
    ai_matches = relationship("AICandidateMatch", back_populates="job_post", cascade="all, delete-orphan")


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Integer, primary_key=True, index=True)
    job_post_id = Column(Integer, ForeignKey("job_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True, index=True)
    
    cover_letter = Column(Text, nullable=True)
    
    # Hiring pipeline stage
    current_stage = Column(String, default="applied", index=True)
    # Stages: applied, screening, shortlisted, interview, technical_test, hr_round, offer, hired, rejected

    ai_match_score = Column(Float, nullable=True)  # 0-100 AI computed
    recruiter_notes = Column(Text, nullable=True)
    rejection_reason = Column(String, nullable=True)

    applied_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    job_post = relationship("JobPost", back_populates="applications")
    student = relationship("Student")
    resume = relationship("Resume")
    pipeline_stages = relationship("HiringPipelineStage", back_populates="application", cascade="all, delete-orphan")


class HiringPipelineStage(Base):
    __tablename__ = "hiring_pipeline_stages"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("job_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    
    stage_name = Column(String, nullable=False)  # screening, shortlisted, interview, technical_test, hr_round, offer, hired
    stage_order = Column(Integer, default=1)
    status = Column(String, default="pending")  # pending, passed, failed, skipped
    
    reviewer_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    feedback = Column(Text, nullable=True)
    score = Column(Float, nullable=True)  # Optional stage score
    
    scheduled_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    application = relationship("JobApplication", back_populates="pipeline_stages")
    reviewer = relationship("User")


class AICandidateMatch(Base):
    __tablename__ = "ai_candidate_matches"

    id = Column(Integer, primary_key=True, index=True)
    job_post_id = Column(Integer, ForeignKey("job_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)

    overall_score = Column(Float, default=0.0)  # 0-100
    skill_match_score = Column(Float, default=0.0)
    experience_score = Column(Float, default=0.0)
    education_score = Column(Float, default=0.0)
    resume_quality_score = Column(Float, default=0.0)
    cgpa_score = Column(Float, default=0.0)

    breakdown = Column(JSON, nullable=True)  # Detailed AI analysis breakdown
    recommendation = Column(String, nullable=True)  # "Strong Match", "Good Fit", "Moderate", "Weak Match"
    
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    job_post = relationship("JobPost", back_populates="ai_matches")
    student = relationship("Student")
