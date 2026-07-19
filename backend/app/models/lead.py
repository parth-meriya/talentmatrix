from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, index=True, nullable=False)
    category = Column(String, index=True)
    address = Column(Text, nullable=True)
    rating = Column(Float, default=0.0)
    rating_count = Column(Integer, default=0)
    website_available = Column(Boolean, default=False)
    opportunity_score = Column(Float, default=0.0)
    contact_info = Column(JSON, nullable=True) # Public contact details (phone/email) if scraped
    phone = Column(String, nullable=True)
    status = Column(String, default="new") # new, auditing, contact_made, converted, ignored
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="leads")
