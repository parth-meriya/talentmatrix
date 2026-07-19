from sqlalchemy import Column, Integer, Float, ForeignKey, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class AuditReport(Base):
    __tablename__ = "audit_reports"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    
    # Individual Scores (out of 100)
    website_score = Column(Float, default=0.0)
    seo_score = Column(Float, default=0.0)
    brand_score = Column(Float, default=0.0)
    trust_score = Column(Float, default=0.0)
    performance_score = Column(Float, default=0.0)
    mobile_score = Column(Float, default=0.0)
    security_score = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)

    # Generated Sections (JSON structured data)
    website_recommendation = Column(JSON, nullable=True) # Required pages
    suggested_features = Column(JSON, nullable=True)     # Suggested features
    seo_strategy = Column(JSON, nullable=True)           # Keywords, Content strategy
    branding_suggestions = Column(JSON, nullable=True)   # Palettes, visual style, font
    website_blueprint = Column(JSON, nullable=True)      # Page-by-page sections, flow
    security_checklist = Column(JSON, nullable=True)     # Security requirements
    
    # AI Prompt (Cursor & Antigravity structured text prompt)
    ai_prompt = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    business = relationship("Business", back_populates="audit")
