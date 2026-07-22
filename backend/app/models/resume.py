from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Text, Boolean, Float
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship

class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    file_url = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    file_type = Column(String, default="pdf")
    file_hash = Column(String, nullable=True)
    version_number = Column(Integer, default=1)
    
    # Workflow Statuses: pending, approved, rejected, needs_revision, archived
    status = Column(String, default="pending", index=True)
    is_active = Column(Boolean, default=False, index=True)
    is_archived = Column(Boolean, default=False)
    
    # Admin Review Metrics
    review_feedback = Column(Text, nullable=True)
    review_rating = Column(Float, nullable=True)  # 1.0 to 5.0 rating
    checklist = Column(JSON, nullable=True)  # { formatting: bool, projects: bool, skills: bool, experience: bool, education: bool, links: bool, grammar: bool, overall_quality: bool }
    
    parsed_data = Column(JSON, nullable=True)  # Mapped skills, scores, education, experience, feedback
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student", back_populates="resumes")
