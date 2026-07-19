from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Proposal(Base):
    __tablename__ = "proposals"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="SET NULL"), nullable=True, index=True)
    
    title = Column(String, default="Website Development Proposal")
    summary = Column(Text, nullable=True)
    website_scope = Column(JSON, nullable=True) # JSON list of items or details
    timeline = Column(Text, nullable=True)
    pricing = Column(JSON, nullable=True)       # Pricing details (phases or total)
    deliverables = Column(JSON, nullable=True)  # List of items
    technology_stack = Column(JSON, nullable=True) # Tech details
    maintenance_plan = Column(Text, nullable=True)
    status = Column(String, default="draft")    # draft, sent, accepted, declined
    pdf_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    client = relationship("Client", back_populates="proposals")
    business = relationship("Business", back_populates="proposals")
