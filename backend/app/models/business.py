from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Business(Base):
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, index=True, nullable=False)
    category = Column(String, index=True)
    address = Column(Text)
    phone = Column(String, nullable=True)
    website = Column(String, nullable=True)
    google_rating = Column(Float, default=0.0)
    review_count = Column(Integer, default=0)
    working_hours = Column(JSON, nullable=True) # Dict of working hours
    photos = Column(JSON, nullable=True) # List of image URLs
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    services = Column(JSON, nullable=True) # List of services
    logo_url = Column(String, nullable=True)
    opportunity_score = Column(Float, default=0.0)
    status = Column(String, default="pending") # pending, audited, contact_made
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    owner = relationship("User", back_populates="businesses")
    audit = relationship("AuditReport", back_populates="business", uselist=False, cascade="all, delete-orphan")
    proposals = relationship("Proposal", back_populates="business", cascade="all, delete-orphan")
