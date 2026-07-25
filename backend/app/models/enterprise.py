from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Float, Text, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship


class CompanyDocument(Base):
    __tablename__ = "company_documents"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    title = Column(String, nullable=False, index=True)
    document_type = Column(String, default="Hiring Policy", index=True) 
    # Document types: Offer Template, Hiring Policy, Internship Letter, NDA, Training Document, Company Brochure, JD Template
    file_url = Column(String, nullable=False)
    version = Column(String, default="v1.0")
    file_size_bytes = Column(Integer, default=0)
    is_secured = Column(Boolean, default=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    company = relationship("Company")
    created_by = relationship("User")


class TalentPool(Base):
    __tablename__ = "talent_pools"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    name = Column(String, nullable=False, index=True)  # e.g. "Frontend Pool", "AI Engineers", "2027 Batch"
    description = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)  # ["React", "Python", "High Potential"]

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    company = relationship("Company")
    candidates = relationship("TalentPoolCandidate", back_populates="talent_pool", cascade="all, delete-orphan")


class TalentPoolCandidate(Base):
    __tablename__ = "talent_pool_candidates"

    id = Column(Integer, primary_key=True, index=True)
    talent_pool_id = Column(Integer, ForeignKey("talent_pools.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)

    notes = Column(Text, nullable=True)
    is_favorite = Column(Boolean, default=False)
    tags = Column(JSON, nullable=True)

    added_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    talent_pool = relationship("TalentPool", back_populates="candidates")
    student = relationship("Student")


class InterviewFeedback(Base):
    __tablename__ = "interview_feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("job_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    interviewer_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    technical_rating = Column(Float, default=5.0)  # 1-10 scale
    communication_rating = Column(Float, default=5.0)
    problem_solving_rating = Column(Float, default=5.0)
    confidence_rating = Column(Float, default=5.0)
    coding_rating = Column(Float, default=5.0)
    behaviour_rating = Column(Float, default=5.0)

    overall_recommendation = Column(String, default="Hire")  # Strong Hire, Hire, Hold, Reject
    comments = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    application = relationship("JobApplication", backref="feedbacks")
    interviewer = relationship("User")


class RecruitmentEvent(Base):
    __tablename__ = "recruitment_events"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    title = Column(String, nullable=False, index=True)
    event_type = Column(String, default="Interview", index=True)  # Interview, Campus Drive, Deadline, Offer Expiry, Event
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    location_or_link = Column(String, nullable=True)
    description = Column(Text, nullable=True)

    student_ids = Column(JSON, nullable=True)  # Associated students

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    company = relationship("Company")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    message_text = Column(Text, nullable=False)
    attachment_url = Column(String, nullable=True)
    attachment_type = Column(String, nullable=True)  # resume, document, interview_link, image

    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    sender = relationship("User", foreign_keys=[sender_user_id])
    receiver = relationship("User", foreign_keys=[receiver_user_id])


class DigitalOffer(Base):
    __tablename__ = "digital_offers"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("job_applications.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    job_post_id = Column(Integer, ForeignKey("job_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)

    offer_letter_url = Column(String, nullable=False)
    salary_offered = Column(Float, nullable=False)  # LPA
    joining_date = Column(DateTime, nullable=True)
    
    status = Column(String, default="pending", index=True)  # pending, accepted, rejected, expired
    rejection_reason = Column(Text, nullable=True)

    joining_checklist = Column(JSON, nullable=True)  # [{"task": "Upload ID proof", "completed": false}]
    student_uploaded_docs = Column(JSON, nullable=True)  # [{"doc_name": "Aadhaar.pdf", "url": "/static/..."}]
    joining_instructions = Column(Text, nullable=True)

    accepted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    application = relationship("JobApplication", backref="digital_offer")
    student = relationship("Student")
    job_post = relationship("JobPost")
    company = relationship("Company")


class FraudRiskLog(Base):
    __tablename__ = "fraud_risk_logs"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)

    risk_score = Column(Float, default=0.0)  # 0-100 score
    risk_level = Column(String, default="Low", index=True)  # Low, Medium, High, Critical
    
    flagged_reasons = Column(JSON, nullable=True)  # ["Duplicate Resume Hash", "Copied Github Repo", "Skill Mismatch"]
    details = Column(JSON, nullable=True)

    is_resolved = Column(Boolean, default=False)
    resolution_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student")


class SystemAuditLog(Base):
    __tablename__ = "system_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    user_email = Column(String, nullable=True)
    user_role = Column(String, nullable=True)

    action = Column(String, nullable=False, index=True)  # e.g. "OFFER_ISSUED", "CANDIDATE_SHORTLISTED", "STUDENT_APPROVED"
    resource_type = Column(String, nullable=True, index=True)  # "JobApplication", "Student", "Company"
    resource_id = Column(Integer, nullable=True)

    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)

    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    device_info = Column(String, nullable=True)

    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    user = relationship("User")
