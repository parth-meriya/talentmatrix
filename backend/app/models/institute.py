from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship

class Institute(Base):
    __tablename__ = "institutes"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    code = Column(String, unique=True, index=True, nullable=True)
    domain = Column(String, unique=True, index=True, nullable=True)
    logo_url = Column(String, nullable=True)
    website = Column(String, nullable=True)
    address = Column(String, nullable=True)
    city = Column(String, nullable=True)
    state = Column(String, nullable=True)
    country = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    subscription_status = Column(String, default="active")  # active, trial, suspended
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    students = relationship("Student", back_populates="institute", cascade="all, delete-orphan")
    admins = relationship("InstituteAdmin", back_populates="institute", cascade="all, delete-orphan")
    assessments = relationship("Assessment", back_populates="institute", cascade="all, delete-orphan")

class InstituteAdmin(Base):
    __tablename__ = "institute_admins"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    institute_id = Column(Integer, ForeignKey("institutes.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name = Column(String, nullable=False)
    employee_id = Column(String, nullable=True)
    designation = Column(String, nullable=True)
    office_address = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="institute_admin_profile")
    institute = relationship("Institute", back_populates="admins")
