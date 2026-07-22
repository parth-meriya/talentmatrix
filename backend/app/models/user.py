from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=True)
    phone = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)
    cover_url = Column(String, nullable=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="student", index=True)  # super_admin, institute_admin, student
    is_active = Column(Boolean, default=True)
    two_factor_enabled = Column(Boolean, default=False)
    last_login = Column(DateTime, nullable=True)
    notification_preferences = Column(JSON, nullable=True)
    refresh_token = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    student_profile = relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    institute_admin_profile = relationship("InstituteAdmin", back_populates="user", uselist=False, cascade="all, delete-orphan")
