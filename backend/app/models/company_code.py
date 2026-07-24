from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship


class CompanyRegistrationCode(Base):
    __tablename__ = "company_registration_codes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)
    target_company_name = Column(String, nullable=True)
    status = Column(String, default="active", index=True)  # active, used, approved, rejected, expired
    
    created_by_admin_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    used_by_company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    used_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    created_by_admin = relationship("User", foreign_keys=[created_by_admin_id])
    used_by_company = relationship("Company", foreign_keys=[used_by_company_id])
    used_by_user = relationship("User", foreign_keys=[used_by_user_id])
