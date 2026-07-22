from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Text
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
    version_number = Column(Integer, default=1)
    
    # Workflow Statuses: pending, approved, rejected
    status = Column(String, default="pending", index=True)
    review_feedback = Column(Text, nullable=True)
    
    parsed_data = Column(JSON, nullable=True)  # Mapped skills, scores, education, experience, feedback
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student", back_populates="resumes")
